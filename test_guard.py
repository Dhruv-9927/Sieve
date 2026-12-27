from research import Guard, Query
import pytest


def test_privacy(tmp_path):
    u = set(range(600))
    g = Guard(u, tmp_path)
    assert g.release(set(range(500))) == 500
    g.save()
    g = Guard(u, tmp_path)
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
