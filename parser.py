import json
import re
from pathlib import Path
from typing import Generator


def parse_jsonl(path: str | Path) -> Generator[tuple[int, dict], None, None]:
    """
    Read a tab-delimited JSONL file and yield (wall_ms, event_dict) for every non-metadata line.
    Line format: "<wall_ms>\t<json_payload>"
    Skip empty lines, malformed lines, and lines where line_type == "metadata".
    wall_ms comes from the first column (int).
    """
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n\r")
            if not line:
                continue
            parts = line.split("\t", 1)
            if len(parts) != 2:
                continue
            wall_ms_str, payload_str = parts
            try:
                wall_ms = int(wall_ms_str)
            except ValueError:
                continue
            try:
                event = json.loads(payload_str)
            except json.JSONDecodeError:
                continue
            if event.get("line_type") == "metadata":
                continue
            yield wall_ms, event


def extract_metadata(path: str | Path) -> dict:
    """
    Read only the first line of the JSONL file.
    Parse the JSON payload after the tab.
    Return the "market" dict from inside the metadata object.
    If the first line is not metadata, raise ValueError.
    """
    with open(path, "r", encoding="utf-8") as f:
        first_line = f.readline().rstrip("\n\r")
    if not first_line:
        raise ValueError("Empty first line")
    parts = first_line.split("\t", 1)
    if len(parts) != 2:
        raise ValueError("First line missing tab delimiter")
    _, payload_str = parts
    event = json.loads(payload_str)
    if event.get("line_type") != "metadata":
        raise ValueError("First line is not metadata")
    return event["market"]


def extract_team_name(question: str) -> str:
    r"""
    Extract the first team name from a Polymarket question string.
    Patterns to handle:
      - "Counter-Strike: Team Falcons vs Spirit (BO3) ..."
      - "Counter-Strike: Team Falcons vs Spirit - Map 1 Winner"
    Use regex: r"Counter-Strike:\s*(.+?)\s+vs\s+(.+?)(?:\s*[-(]|$)"
    Return the first captured group (team A name) stripped of whitespace.
    If no match, return "Team_A".
    """
    pattern = r"Counter-Strike:\s*(.+?)\s+vs\s+(.+?)(?:\s*[-(]|$)"
    match = re.search(pattern, question)
    if match:
        return match.group(1).strip()
    return "Team_A"


def sanitize_name(name: str) -> str:
    """
    Replace any non-alphanumeric, non-underscore char with underscore.
    Collapse multiple underscores. Strip leading/trailing underscores.
    """
    result = re.sub(r"[^a-zA-Z0-9_]", "_", name)
    result = re.sub(r"_+", "_", result)
    return result.strip("_")


def get_team_a_token_id(token_map: dict[str, str], team_name: str) -> str | None:
    """
    token_map maps token_id -> sanitized_team_name.
    Find the token_id whose value matches sanitize_name(team_name).
    Return the token_id, or None if not found.
    """
    sanitized = sanitize_name(team_name)
    for token_id, name in token_map.items():
        if name == sanitized:
            return token_id
    return None
