"""Build a standalone snapshot using only ID, track and presentation format."""
import argparse
import csv
import json
import re
import subprocess
from datetime import datetime
from itertools import chain
from pathlib import Path

root = Path(__file__).resolve().parent
marker = '<script id="dataset" type="application/json">null</script>'


def published_snapshots():
    """Read only the datasets already published on this checkout's pages branch."""
    git = ["git", "-C", str(root)]
    commits = subprocess.check_output(
        git + ["rev-list", "--reverse", "--first-parent", "pages", "--", "index.html"]
    ).splitlines()
    # 一次读取各版 HTML，避免每个小时都为每个旧版本启动一次 Git。
    requests = b"".join(commit + b":index.html\n" for commit in commits)
    blobs = subprocess.check_output(git + ["cat-file", "--batch"], input=requests)
    offset = 0
    for _ in commits:
        header_end = blobs.index(b"\n", offset)
        size = int(blobs[offset:header_end].split()[-1])
        offset = header_end + 1
        match = re.search(rb'<script id="dataset" type="application/json">(.*?)</script>',
                          blobs[offset:offset + size], re.S)
        if not match:
            raise ValueError("Missing published snapshot data")
        yield json.loads(match[1])
        offset += size + 1


def history(snapshots):
    """Publish counts only. A paper returning to the list is never new twice."""
    seen = set()
    events = []
    previous = None
    for snapshot in snapshots:
        # 旧页面以 CST 标注北京时间。沿用快照显示时间，不能用发布提交时间代替。
        stamp = re.search(r"(\d{4}-\d\d-\d\d \d\d:\d\d) (?:CST|UTC\+8)$", snapshot["label"])
        if not stamp:
            raise ValueError("History requires a timestamp in UTC+8")
        at = datetime.strptime(stamp[1], "%Y-%m-%d %H:%M").isoformat(timespec="minutes")
        current = {pid: int(track.split(".")[0]) for pid, track, _ in snapshot["rows"]}
        if previous is None:
            baseline = {"at": at, "visible": len(current)}
        else:
            if at < last:
                raise ValueError("Snapshot times must be chronological")
            added = current.keys() - previous.keys()
            missing = previous.keys() - current.keys()
            if added or missing:
                tracks = {current[p] for p in added} | {previous[p] for p in missing}
                events.append(dict(start=last, end=at, new=len(added - seen),
                                   returned=len(added & seen), missing=len(missing),
                                   visible=len(current), tracks=sorted(tracks)))
        # 无变化的快照也能缩短下一次变动的时间区间。
        seen.update(current)
        last, previous = at, current
    return dict(baseline=baseline, cumulative=len(seen), events=events[::-1])


def build(source, label, dest, *, with_history=False):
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
    snapshot = dict(label=label, rows=rows)
    if with_history:
        snapshot["history"] = history(chain(published_snapshots(), [snapshot]))
    data = json.dumps(snapshot).replace("<", r"\u003c")
    template = (root / "index.html").read_text()
    assert template.count(marker) == 1
    with dest.open("x", encoding="utf-8") as output:
        output.write(template.replace(marker, marker.replace("null", data)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("label")
    parser.add_argument("dest", type=Path)
    parser.add_argument("--history", action="store_true", help="Include changes from the local pages branch")
    args = parser.parse_args()
    build(args.source, args.label, args.dest, with_history=args.history)
