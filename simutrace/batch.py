"""Detect cross-session records, replayed actions and missing or reordered sequence numbers."""
import argparse
import json
import math
import sys


def check(data):
    sid = data["session_id"]
    events = data["entries"]
    if not isinstance(sid, str) or not sid.strip() or not isinstance(events, list) or not events:
        raise ValueError("invalid trace")
    seen = set()
    issues = []
    for n, event in enumerate(events, 1):
        if event["session_id"] != sid:
            issues.append([n, "session_mismatch"])
        key = event["action_id"]
        if not isinstance(key, str) or not key.strip():
            raise ValueError("invalid action")
        if key in seen:
            issues.append([n, "duplicate_action"])
        seen.add(key)
        seq = event.get("sequence_number")
        if type(seq) is not int or seq != n:
            issues.append([n, "sequence_mismatch"])
    return {"consistent": not issues, "events": len(events), "issues": issues}


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def finite(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("non-finite number")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=argparse.FileType("r", encoding="utf-8-sig"), default=sys.stdin)
    args = parser.parse_args()
    failed = False
    count = 0
    for count, line in enumerate(args.file, 1):
        try:
            data = json.loads(line, object_pairs_hook=unique, parse_constant=finite, parse_float=finite)
            if not isinstance(data, dict):
                raise ValueError("expected object")
            result = check(data)
            print(json.dumps({"line": count, "result": result}, allow_nan=False))
        except (KeyError, ValueError, TypeError, IndexError, OverflowError, RecursionError):
            failed = True
            print(json.dumps({"line": count, "error": "invalid_input"}))
    return int(failed or not count)


if __name__ == "__main__":
    sys.exit(main())
