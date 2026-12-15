"""Copy an SQLite database using the consistent snapshot API."""

import argparse
import sqlite3
from contextlib import closing
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    source = args.source.resolve()
    destination = args.destination.resolve()
    if source == destination:
        parser.error("Use two distinct database paths")
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as origin:
        if origin.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise SystemExit("Source integrity check failed")
        with closing(sqlite3.connect(destination)) as target:
            origin.backup(target)
            if target.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise SystemExit("Destination integrity check failed")
    print("SQLite integrity check: ok")


if __name__ == "__main__":
    main()
