import csv
import random
import duckdb
import pytest
from assurance import plant
from pipeline import build, baseline
from source_csv import InputFailure


@pytest.mark.parametrize("order", ["valid-first", "valid-last", "shuffled"])
@pytest.mark.parametrize("missing", ["", "1982-02-30"])
def test_patient_selection(tmp_path, order, missing):
    plant(tmp_path)
    path = tmp_path / "patients.csv"
    with path.open(newline="") as f:
        header, *rows = csv.reader(f)
    # Duplicate the valid records and add two incomplete rows per affected ID.
    valid = rows + rows[1:21]
    incomplete = [[f"test{i}", missing, "", "", "", ""] for i in range(1, 21)] * 2
    data = valid + incomplete if order == "valid-first" else incomplete + valid
    if order == "shuffled":
        random.Random(123).shuffle(data)
    with path.open("w", newline="") as f:
        csv.writer(f).writerows([header, *data])
    report = build(tmp_path, tmp_path)["files"]["patients"]
    assert report["accepted"] == 41 and report["duplicates"] == 20
    assert report["rejected"] == report["rules"]["invalid date"] == 40
    with duckdb.connect(str(tmp_path / "clinical.duckdb"), read_only=True) as c:
        assert len(baseline(c)) == 21


def test_conflicting_valid_birth_dates_stop_build(tmp_path):
    plant(tmp_path)
    with (tmp_path / "patients.csv").open("a", newline="") as f:
        csv.writer(f).writerow(["test1", "1981-01-01", "", "", "", ""])
    with pytest.raises(InputFailure, match="conflicting birth dates"):
        build(tmp_path, tmp_path)


def test_equivalent_dates_prefer_complete_record(tmp_path):
    plant(tmp_path)
    path = tmp_path / "patients.csv"
    with path.open(newline="") as f:
        header, *rows = csv.reader(f)
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header + ["deathdate"])
        writer.writerows(r + [""] for r in rows)
        writer.writerow(["test1", "1982-01-01T12:00:00Z", "", "", "", "", "2024-02-01"])
    build(tmp_path, tmp_path)
    with duckdb.connect(str(tmp_path / "clinical.duckdb"), read_only=True) as c:
        assert c.execute("select count(death) from patients").fetchone()[0] == 1
