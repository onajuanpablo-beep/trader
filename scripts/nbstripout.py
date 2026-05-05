#!/usr/bin/env python3
"""
Minimal notebook output stripper. Reads a notebook JSON on stdin and
writes a stripped copy to stdout. Wired up as a git clean filter so
dashboard.ipynb commits don't churn on outputs.

Equivalent to `nbstripout` for our needs but with no external dependency.
"""
import json
import sys


def strip(nb: dict) -> dict:
    for cell in nb.get("cells", []):
        if cell.get("cell_type") == "code":
            cell["outputs"] = []
            cell["execution_count"] = None
            cell.get("metadata", {}).pop("execution", None)
    nb.get("metadata", {}).pop("widgets", None)
    return nb


if __name__ == "__main__":
    nb = json.load(sys.stdin)
    json.dump(strip(nb), sys.stdout, indent=1, ensure_ascii=False)
    sys.stdout.write("\n")
