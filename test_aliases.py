import duckdb
import pytest
from assurance import plant
from normalize import classify
from pipeline import build, baseline


@pytest.mark.parametrize(
    "label",
    [
        "Sitagliptin phosphate 50 MG / Metformin hydrochloride 500 MG",
        "METFORMIN HCl with sitagliptin phosphate monohydrate 50 mg",
        "Janumet 50 MG / 500 MG",
        "24 HR JANUMET XR 50/1000",
        "50 MG / 500 MG [Janumet]",
    ],
)
def test_reviewed_aliases(label):
    assert classify(label) == (["metformin", "sitagliptin"], "combination")


def test_unrelated_names():
    assert classify("NotJanumet 50 mg") == ([], "unresolved")
    assert classify("Unknown phosphate with metformin") == (["metformin"], "ambiguous")


def test_brand_only_and_earlier_start(tmp_path):
    plant(tmp_path)
    meds = tmp_path / "medications.csv"
    meds.write_text(
        meds.read_text().replace("Other / MeTFORMIN HCl 500 MG", "JANUMET XR 50/500")
    )
    with meds.open("a") as f:
        f.write("test1,1999-12-31,111,Janumet 50 MG / 500 MG,\n")
    assert build(tmp_path, tmp_path)["verified"]
    with duckdb.connect(str(tmp_path / "clinical.duckdb"), read_only=True) as c:
        assert len(baseline(c)) == 20
        assert (
            c.execute(
                "select count(distinct p) from medications where list_contains(drug,'sitagliptin')"
            ).fetchone()[0]
            == 41
        )
