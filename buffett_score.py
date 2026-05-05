"""
Print a 12-tenet Buffett scorecard for every ticker in
$TMPDIR/buffett_raw.json (produced by fetch_buffett_data.py).
"""
import datetime
import json
import os
import tempfile

from src.buffett import format_detailed_report, format_summary_table, score_all


def main() -> None:
    path = os.path.join(tempfile.gettempdir(), "buffett_raw.json")
    with open(path) as f:
        raw = json.load(f)

    today = datetime.date.today().isoformat()
    scorecards = score_all(raw)
    print(format_summary_table(scorecards, today))
    print(format_detailed_report(scorecards, today))


if __name__ == "__main__":
    main()
