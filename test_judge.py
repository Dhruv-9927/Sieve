from judge import compare, judge
from assurance import plant
from raw import FILES
from zipfile import ZipFile


def test_archive(tmp_path):
    plant(tmp_path)
    archive = tmp_path / "input.zip"
    with ZipFile(archive, "w") as z:
        for name in FILES:
            f = tmp_path / (name + ".csv")
            z.write(f, "data/" + f.name)
    assert compare(tmp_path, archive) == "Identical"
    assert compare(tmp_path, None) == "Unverified"
    (tmp_path / "patients.csv").write_text("other")
    assert compare(tmp_path, archive) == "Different"


def test_judge(tmp_path):
    plant(tmp_path)
    result = judge(tmp_path, tmp_path)
    assert result["status"] == "Passed"
    assert result["primary"]["count"] == 21
