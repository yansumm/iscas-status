"""Build a standalone snapshot using only ID, track and presentation format."""
import csv
import json
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
marker = '<script id="dataset" type="application/json">null</script>'


def build(source, label, dest):
    if dest.resolve().is_relative_to(root):
        raise ValueError("Keep generated snapshots outside the source repository")
    seen = set()
    rows = []
    with source.open(encoding="utf-8-sig", newline="") as f:
        for record in csv.DictReader(f):
            pid, track, decision = (record[key].strip() for key in
                                    ("paper_id", "track_id", "decision"))
            fmt = decision.removeprefix("Accept as ")
            if (not re.fullmatch(r"[1-9][0-9]{0,11}", pid) or pid in seen
                    or not re.fullmatch(r"(?:[1-9]|1[0-7])(?:\.[0-9]+)?", track)
                    or fmt not in ("Poster", "Lecture")):
                raise ValueError(f"Invalid or duplicate CSV record {len(rows)+1}")
            seen.add(pid)
            rows.append([pid, track, fmt])
    if not rows or not label.strip():
        raise ValueError("Provide records and a snapshot label")
    data = json.dumps(dict(label=label, rows=rows)).replace("<", r"\u003c")
    template = (root / "index.html").read_text()
    assert template.count(marker) == 1
    with dest.open("x", encoding="utf-8") as output:
        output.write(template.replace(marker, marker.replace("null", data)))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit('Usage: python3 build.py input.csv "Snapshot date" output.html')
    build(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]))
