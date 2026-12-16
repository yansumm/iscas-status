# ISCAS Status

**[Open the ISCAS 2027 dashboard ↗](https://yansumm.github.io/iscas-status/)**

Explore papers by track and presentation format in your browser.

The dashboard checks for updates hourly. **Last checked** shows when the
latest successful check finished (UTC+8), even if the records stayed the same.
The dashboard can lag behind the conference system. Always confirm decisions
with your official notification.

The `index.html` in this repository is a fictional demo template used by
`build.py`; the published snapshot lives on the `pages` branch.

If you find this project useful, please give it a ⭐ by clicking **Star** at the
top right of the [GitHub repository](https://github.com/yansumm/iscas-status).

## Using the dashboard

Select a bar or a track, filter Lecture or Poster, and search by partial paper
ID or exact subtrack (e.g. 12.10). Click the ID heading to reverse the order.
The chart always summarizes the entire snapshot. Missing records have no
decision implied. Track names are abbreviated from the
[conference track list](https://epapers2.org/iscas2027/ESR/reviewer_signup.php).

**Visibility history** compares consecutive published snapshots in UTC+8.
Each window covers the time between observations. The first snapshot is the
baseline. Only windows with list changes appear. **New** counts first appearances,
**Back** counts returning papers, and **Missing** counts papers that left the
list. **Visible** is the total at the end of the window. A paper can disappear
and return without increasing **Ever seen**. **Now missing** counts previously
seen papers absent from the latest snapshot. These observations cannot establish
withdrawals or changes to official decisions.

You can also open [index.html](index.html) locally after downloading the repository.
No installation or backend is required.

## Create a snapshot

Use Python 3.10+ with a UTF-8 CSV of records you have permission to share:

```csv
paper_id,track_id,decision
90001,12.10,Accept as Poster
90002,10.3,Accept as Lecture
```

```sh
python3 build.py example.csv "Example snapshot" ../snapshot.html
```

Use a new output filename outside the checkout. By default only the three columns shown
above and the label are embedded. Each ID must be unique. The HTML contains
every included record, even when filtered. Review publication rights before
distributing it. Snapshots are static and must be rebuilt when data changes.

To include aggregate history, use a full local `pages` branch containing
previously published snapshots from the same dataset. Use dates in UTC+8.
The history section contains only time windows, track numbers, and counts.
Only the current list includes individual records.

```sh
python3 build.py example.csv "Last checked · 2027-01-05 14:00 UTC+8" ../timeline.html --history
```

## Deploy your own copy with GitHub Pages

This repository publishes the snapshot from the `pages` branch, which contains
only the built `index.html`. To deploy your own copy: for a demo, publish the
root of your main branch; for a reviewed snapshot, put only the approved HTML
file, named `index.html`, at the root of a separate Pages branch. Never publish
source CSV files.

## Tests

Install Python Playwright and its Chromium browser, then run
`python3 test.py` from the checkout. Tests use synthetic data only.

MIT license for code. No rights to conference data are granted.
