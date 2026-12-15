"""List only the incidents due for a routine check on the supplied UK date."""

import json
import sys
from datetime import date
from pathlib import Path


def due(status, day):
    if status in {
        "Restored",
        "Remediated",
        "Impact assessed",
        "Resolved",
        "Historical",
        "Closed",
    }:
        return False
    if status == "Contained":
        return day.weekday() == 0
    return True


if __name__ == "__main__":
    day = date.fromisoformat(sys.argv[1])
    for path in sorted(Path(__file__).with_name("incidents").glob("*.json")):
        case = json.loads(path.read_text(encoding="utf8"))
        if due(case["status"], day):
            print(path.stem, case["name"], case["status"], case["timeline"][-1]["date"])
