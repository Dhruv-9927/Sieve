"""Private single-writer blockchain of event commitments. Local trust, no consensus."""

import hashlib, hmac, json, sqlite3
from datetime import datetime, timezone
from contextlib import closing


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


class Chain:
    def __init__(self, home):
        self.path = home / "audit.sqlite3"
        self.key = hmac.digest(
            (home / "secret.key").read_bytes(), b"sieve-ledger-v1", "sha256"
        )
        with closing(sqlite3.connect(self.path)) as db:
            db.execute(
                "create table if not exists blocks(height integer primary key,previous text,kind text,created text,commitment text,signature text,digest text)"
            )
            db.commit()

    def verify(self, db):
        parent = "0" * 64
        rows = []
        for row in db.execute("select * from blocks order by height"):
            if (
                row[0] != len(rows) + 1
                or row[1] != parent
                or not hmac.compare_digest(
                    row[5], hmac.digest(self.key, encode(row[:5]), "sha256").hex()
                )
                or hashlib.sha256(encode(row[:6])).hexdigest() != row[6]
            ):
                raise ValueError("Invalid audit chain")
            parent = row[6]
            rows.append(
                dict(
                    height=row[0],
                    kind=row[2],
                    created=row[3],
                    previous=row[1],
                    digest=parent,
                )
            )
        return parent, rows

    def append(self, kind, payload):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("begin immediate")
            parent, rows = self.verify(db)
            body = [
                len(rows) + 1,
                parent,
                kind,
                datetime.now(timezone.utc).isoformat(),
                hmac.digest(self.key, encode(payload), "sha256").hex(),
            ]
            body.append(hmac.digest(self.key, encode(body), "sha256").hex())
            digest = hashlib.sha256(encode(body)).hexdigest()
            db.execute("insert into blocks values(?,?,?,?,?,?,?)", body + [digest])
            db.commit()
            return digest

    def status(self):
        with closing(sqlite3.connect(self.path)) as db:
            head, rows = self.verify(db)
            return dict(head=head, height=len(rows), blocks=rows[-8:][::-1], valid=True)
