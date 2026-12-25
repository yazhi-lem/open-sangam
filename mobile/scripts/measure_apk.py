#!/usr/bin/env python3
"""Measure one APK for the size budget (#215).

Both build types are measured by this one script. A second copy of the loop is a
second definition of ``webAssetsBytes``, and the budget would then measure
whichever copy happened to run on that job.

Usage: python3 scripts/measure_apk.py <apk>   # the measurement as JSON on stdout

This does no checking. ``apkBudget.mjs`` owns the limits and the verdict; this
file only reports what the archive contains.

Exit codes: 0 measured, 2 unreadable input (missing, corrupt, wrong arguments).
1 is never returned here — it is the budget's "over the limit" code, and a
measurement that failed must not read as a breach.
"""

import json
import pathlib
import sys
import zipfile

# Entries under this prefix are the bundled web app, the part a frontend change
# can inflate while Gradle and the SDK stay the same. It must agree with
# WEB_ASSETS_PREFIX in apkBudget.mjs; a test holds the two together.
WEB_ASSETS_PREFIX = "assets/public/"

# How many of the largest entries to hand to the report. Enough to name the
# cause of a regression, short enough to stay readable in the job summary.
LARGEST_ENTRIES = 15


def measure(apk):
    with zipfile.ZipFile(apk) as archive:
        entries = archive.infolist()
        public = [entry for entry in entries if entry.filename.startswith(WEB_ASSETS_PREFIX)]
        return {
            "downloadBytes": apk.stat().st_size,
            "payloadBytes": sum(entry.file_size for entry in entries),
            "webAssetsBytes": sum(entry.file_size for entry in public),
            "fileCount": len(entries),
            "largest": [
                {"name": entry.filename, "bytes": entry.file_size}
                for entry in sorted(entries, key=lambda entry: entry.file_size, reverse=True)[:LARGEST_ENTRIES]
            ],
        }


def main(argv):
    if len(argv) != 2:
        print("usage: python3 scripts/measure_apk.py <apk>", file=sys.stderr)
        return 2
    apk = pathlib.Path(argv[1])
    if not apk.is_file():
        # An absent APK is a broken workflow, not a measurement of 0 bytes.
        print(f"measure_apk: no such APK: {apk}", file=sys.stderr)
        return 2
    try:
        measured = measure(apk)
    except (zipfile.BadZipFile, OSError) as error:
        # A truncated or corrupt APK is the same kind of broken workflow as an
        # absent one: the step must fail, and it must not fail with the breach
        # exit code (1), which the budget owns.
        print(f"measure_apk: not a readable APK: {apk}: {error}", file=sys.stderr)
        return 2
    print(json.dumps(measured))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
