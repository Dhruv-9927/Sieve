"""Optional download of just the four MITRE Coherent files listed in the brief."""

from pathlib import Path
import hashlib, urllib.request, shutil, tempfile

BASE = "https://synthea-open-data.s3.amazonaws.com/coherent/unzipped/csv/"
EXPECTED = {
    "conditions.csv": "F2BF7D3AC48C8EF13BA24D3AB27EB6A2936E1EF117D458B6AC75AF5DC2122203",
    "medications.csv": "24B77210359A7A68FDB040913C701D3500D7FCE6902770D707160409345764C1",
    "observations.csv": "EF55FDFDB58FA4C7320BC335DABA41EBDE87C5891D544FAC6C8D85642F5AB8D7",
    "patients.csv": "74D1C883FF5642B615709C3C5BAAE3772904840CD98F17317026CA424E8BFAC3",
}


def fetch(dest):
    dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        for name, digest in EXPECTED.items():
            path = dest / name
            file = path if path.exists() else Path(tmp) / name
            if not file.exists():
                with (
                    urllib.request.urlopen(BASE + name, timeout=120) as r,
                    file.open("xb") as out,
                ):
                    shutil.copyfileobj(r, out)
            with file.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest().upper() != digest:
                    raise SystemExit(
                        "Unexpected version of "
                        + name
                        + ". Stopping without overwriting any file."
                    )
            if file != path:
                file.rename(path)
            print(name, "verified")


if __name__ == "__main__":
    fetch(Path("private"))
