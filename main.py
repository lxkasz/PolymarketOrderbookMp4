"""Orchestrator for generating real-time orderbook MP4 video."""

import heapq
import sys
import time
from pathlib import Path

from config import (
    SETTLE_BID_THRESHOLD, SETTLE_ASK_THRESHOLD,
    LADDER_LEVELS, OUTPUT_DIR, MAX_VIDEO_DURATION_MS,
)
from orderbook import Orderbook
from parser import parse_jsonl, extract_metadata, extract_team_name
from timeline import TimelineTracker
from renderer import Renderer, LadderState
from video_writer import VideoWriter


def build_timeline(
    ml_events: list[tuple[int, dict]],
    map1_events: list[tuple[int, dict]],
):
    """
    Merge two lists of (wall_ms, event) into a single chronological stream.
    Yield tuples of (wall_ms, stream_id, event) where stream_id is "ml" or "map1".
    Uses heapq.merge with key=lambda x: x[0].
    """
    ml_tagged = [(wall_ms, "ml", event) for wall_ms, event in ml_events]
    map1_tagged = [(wall_ms, "map1", event) for wall_ms, event in map1_events]
    return heapq.merge(ml_tagged, map1_tagged, key=lambda x: x[0])


def apply_event(ob: Orderbook, event: dict, token_id: str) -> None:
    """
    Apply a single event to the given Orderbook, but ONLY if it pertains to token_id.
    - If event_type == "book" and event["asset_id"] == token_id:
      ob.replace(event.get("bids", []), event.get("asks", []))
    - If event_type == "price_change": iterate event["price_changes"], apply each where
      asset_id == token_id. Call ob.apply_delta(change["price"], float(change["size"]), change["side"])
    """
    event_type = event.get("event_type")
    if event_type == "book":
        if event.get("asset_id") == token_id:
            ob.replace(event.get("bids", []), event.get("asks", []))
    elif event_type == "price_change":
        for change in event.get("price_changes", []):
            if change.get("asset_id") == token_id:
                ob.apply_delta(change["price"], float(change["size"]), change["side"])


def get_ladder_state(ob: Orderbook | None) -> LadderState | None:
    """
    If ob is None, return None.
    Otherwise return LadderState(bids=ob.top_n_bids(LADDER_LEVELS), asks=ob.top_n_asks(LADDER_LEVELS)).
    """
    if ob is None:
        return None
    return LadderState(bids=ob.top_n_bids(LADDER_LEVELS), asks=ob.top_n_asks(LADDER_LEVELS))


def ms_to_iso(wall_ms: int) -> str:
    """Convert wall_ms to ISO-8601 UTC string like 2026-04-18T14:30:10Z."""
    import datetime
    seconds = wall_ms // 1000
    dt = datetime.datetime.fromtimestamp(seconds, tz=datetime.timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> None:
    """Orchestrator that ties together all modules to generate a real-time orderbook MP4 video."""
    if len(sys.argv) < 2:
        print("Usage: python main.py <match_folder_path>")
        sys.exit(1)

    folder = Path(sys.argv[1])
    slug = folder.name

    moneyline_path = folder / f"{slug}.jsonl"
    map1_path = folder / f"{slug}-game1.jsonl"

    if not moneyline_path.exists():
        print(f"Error: Moneyline file not found: {moneyline_path}")
        sys.exit(1)
    if not map1_path.exists():
        print(f"Error: Map1 file not found: {map1_path}")
        sys.exit(1)

    # Extract metadata from both files
    moneyline_metadata = extract_metadata(moneyline_path)
    map1_metadata = extract_metadata(map1_path)

    # Extract team name from moneyline question
    team_name = extract_team_name(moneyline_metadata["Question"])

    # Token IDs: first token in ClobTokenIds is Team A
    ml_token_id = moneyline_metadata["ClobTokenIds"][0]
    map1_token_id = map1_metadata["ClobTokenIds"][0]

    # Initialize orderbooks
    ml_book = Orderbook()
    map1_book = Orderbook()

    # Create generators and convert to lists for peeking
    ml_events = list(parse_jsonl(moneyline_path))
    map1_events = list(parse_jsonl(map1_path))

    # Determine start_ms from first events
    first_ml_wall_ms = ml_events[0][0] if ml_events else 0
    first_map1_wall_ms = map1_events[0][0] if map1_events else 0
    start_ms = min(first_ml_wall_ms, first_map1_wall_ms)

    # Initialize tracker, renderer, and output directory
    timeline = TimelineTracker(start_ms)
    renderer = Renderer(team_name)
    output_dir = Path(OUTPUT_DIR)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{slug}_teamA_orderbook.mp4"

    last_frame = None
    event_count = 0
    frame_count_total = 0
    last_log_time = time.time()
    prev_ml_key = None
    prev_map1_key = None
    total_start_time = time.time()

    # Build unified timeline
    unified_timeline = build_timeline(ml_events, map1_events)

    with VideoWriter(str(output_path)) as writer:
        for wall_ms, stream_id, event in unified_timeline:
            # Hard cap: stop after 20 minutes of video time
            if wall_ms - start_ms >= MAX_VIDEO_DURATION_MS:
                print(f"[Hard Cap] Reached {MAX_VIDEO_DURATION_MS / 1000 / 60:.0f} minutes of video time. Stopping.")
                break

            # Process timeline to get frame count
            frame_count = timeline.process_event(wall_ms)

            # Write duplicate frames if we have a previous frame
            if last_frame is not None and frame_count > 0:
                for _ in range(frame_count):
                    writer.write_frame(last_frame)
                frame_count_total += frame_count

            # Apply event to correct book
            if stream_id == "ml":
                apply_event(ml_book, event, ml_token_id)
            else:
                apply_event(map1_book, event, map1_token_id)

            # Check settlement on ml_book
            bb = ml_book.best_bid()
            ba = ml_book.best_ask()
            settled = (bb is not None and bb >= SETTLE_BID_THRESHOLD) or (
                ba is not None and ba <= SETTLE_ASK_THRESHOLD
            )

            # Extract ladder states
            ml_state = get_ladder_state(ml_book)
            map1_state = get_ladder_state(map1_book)

            # Build comparison keys: tuple of all (price, size) pairs in the ladder
            ml_key = tuple(
                (lvl[0], lvl[1]) if lvl else None for lvl in (ml_state.bids + ml_state.asks)
            ) if ml_state else None
            map1_key = tuple(
                (lvl[0], lvl[1]) if lvl else None for lvl in (map1_state.bids + map1_state.asks)
            ) if map1_state else None

            # Only render if display state changed or this is the first frame
            if ml_key != prev_ml_key or map1_key != prev_map1_key or last_frame is None:
                utc_str = ms_to_iso(wall_ms)
                new_frame = renderer.render_frame(ml_state, map1_state, team_name, utc_str)
                writer.write_frame(new_frame)
                last_frame = new_frame
                frame_count_total += 1
                timeline.commit_frame()
                prev_ml_key = ml_key
                prev_map1_key = map1_key

            event_count += 1

            # Check for settlement
            if settled:
                print(
                    f"[Settlement] Bid={bb}, Ask={ba} at {ms_to_iso(wall_ms)} — stopping."
                )
                break

            # Log progress every 1000 events or every 10 seconds
            if event_count % 1000 == 0 or (time.time() - last_log_time) > 10:
                print(
                    f"Events: {event_count}, Committed ms: {timeline.committed_ms}, "
                    f"Rendered frames: {frame_count_total}"
                )
                last_log_time = time.time()

    elapsed = time.time() - total_start_time
    print(
        f"Done. Events: {event_count}, Rendered frames: {frame_count_total}, "
        f"Elapsed: {elapsed:.1f}s, "
        f"Output: {output_path}"
    )


if __name__ == "__main__":
    main()
