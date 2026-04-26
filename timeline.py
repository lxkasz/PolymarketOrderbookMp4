from config import MAX_IDLE_GAP_MS, FPS


class TimelineTracker:
    def __init__(self, start_ms: int):
        """
        start_ms is the wall_ms of the very first event. This becomes time zero.
        committed_frames tracks how many video frames have been written to the video so far.
        """
        self._committed_frames = round(start_ms / 1000.0 * FPS)

    def process_event(self, wall_ms: int) -> int:
        """
        Compute how many duplicate frames to write before showing the state at wall_ms.
        Steps:
          1. target_frame = round(wall_ms / 1000.0 * FPS)
          2. If target_frame < self._committed_frames, return 0 (no backward jumps).
          3. gap_frames = target_frame - self._committed_frames
          4. If gap_frames > max_idle_frames:
               skipped = gap_frames - max_idle_frames
               print(f"[Timeline] Capped gap {gap_frames} frames -> {max_idle_frames} frames (skipped {skipped} frames)")
               gap_frames = max_idle_frames
          5. self._committed_frames += gap_frames
          6. Return gap_frames (number of duplicate frames to emit).
        """
        target_frame = round(wall_ms / 1000.0 * FPS)

        if target_frame < self._committed_frames:
            return 0

        gap_frames = target_frame - self._committed_frames

        max_idle_frames = round(MAX_IDLE_GAP_MS / 1000.0 * FPS)
        if gap_frames > max_idle_frames:
            skipped = gap_frames - max_idle_frames
            print(f"[Timeline] Capped gap {gap_frames} frames -> {max_idle_frames} frames (skipped {skipped} frames)")
            gap_frames = max_idle_frames

        self._committed_frames += gap_frames
        return gap_frames

    def commit_frame(self) -> None:
        """
        Call this after writing a newly rendered frame to advance the committed frame count.
        """
        self._committed_frames += 1

    @property
    def committed_ms(self) -> float:
        """Read-only access to the current committed time in milliseconds."""
        return self._committed_frames * 1000.0 / FPS
