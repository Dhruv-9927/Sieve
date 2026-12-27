"""Validate structure before DuckDB infers width. Only rewrite files needing repair."""

import csv, tempfile
from contextlib import contextmanager
from pathlib import Path
from raw import FILES


class InputFailure(ValueError):
    def __init__(self, name, reason):
        self.source = name
        self.reason = reason
        super().__init__(f"{name}.csv — {reason}")


@contextmanager
def prepared(file, name):
    bad = []
    blanks = 0
    try:
        with file.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f, strict=True)
            header = next(reader, [])
            keys = [col.lower() for col in header]
            if not header:
                raise InputFailure(name, "empty file")
            if (
                len(keys) != len(set(keys))
                or not set(FILES[name].split()) <= set(keys)
                or "seq" in keys
            ):
                raise InputFailure(name, "missing, duplicate or reserved header")
            for ordinal, row in enumerate(reader, 1):
                if not row:
                    blanks += 1
                elif len(row) != len(keys):
                    bad.append(
                        (
                            name,
                            ordinal,
                            "truncated row" if len(row) < len(keys) else "extra fields",
                        )
                    )
            mixed_endings = isinstance(f.newlines, tuple)
    except (csv.Error, UnicodeError) as e:
        raise InputFailure(
            name,
            "invalid UTF-8"
            if isinstance(e, UnicodeError)
            else "invalid CSV quoting or field size",
        ) from None
    except OSError as e:
        raise InputFailure(name, type(e).__name__) from None
    if not bad and not blanks and not mixed_endings:
        yield file, False, bad, blanks
        return
    # Preserve the original record ordinal through blank lines and rejects.
    with tempfile.TemporaryDirectory() as tmp:
        clean = Path(tmp) / file.name
        with (
            file.open(encoding="utf-8-sig", newline="") as src,
            clean.open("w", encoding="utf8", newline="") as dest,
        ):
            writer = csv.writer(dest)
            writer.writerow(["seq", *header])
            rows = csv.reader(src, strict=True)
            next(rows)
            for ordinal, row in enumerate(rows, 1):
                if len(row) == len(header):
                    writer.writerow([ordinal, *row])
        yield clean, True, bad, blanks
