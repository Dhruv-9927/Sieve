from research import Guard, Query
import pytest


def test_privacy(tmp_path):
    u = set(range(600))
    g = Guard(u, tmp_path, strict=True)
    assert g.release(set(range(500))) == 500
    g.save()
    g = Guard(u, tmp_path, strict=True)
    assert g.release(set(range(495))) is None
    assert g.release(set(range(595))) is None
    assert g.release(set(range(9))) is None
    assert g.release(set(range(10))) == 10
    assert g.release(set()) is None


@pytest.mark.parametrize(
    "args", [dict(age=19), dict(threshold=5.71), dict(patient="x"), dict(operator="=")]
)
def test_fixed(args):
    with pytest.raises(ValueError):
        Query(**args)


def test_cross_version(tmp_path):
    universe = set(range(100))
    guard = Guard(universe, tmp_path, "old", strict=True)
    assert guard.release(set(range(40))) == 40
    guard.save()
    other = Guard(universe, tmp_path, "reordered", strict=True)
    assert other.release(set(range(39))) is None
    assert other.release(set(range(30))) == 30


def test_standard_independent_with_complements(tmp_path):
    u = set(range(600))
    g = Guard(u, tmp_path)
    assert g.release(set(range(500))) == 500
    assert g.release(set(range(495))) == 495
    assert g.release(set(range(495)), set(range(500))) is None
    assert g.release(set(range(599))) is None
    assert g.release(set(range(9))) is None
    assert g.release(set(range(10))) == 10
    assert g.path != Guard(u, tmp_path, strict=True).path
