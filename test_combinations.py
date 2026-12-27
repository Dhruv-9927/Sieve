import pytest
from normalize import classify


@pytest.mark.parametrize("sep", ["/", "+", "with", "AND", "&", ";", ","])
def test_both_components(sep):
    assert classify(f"Sitagliptin 50 MG {sep} METFORMIN 500 MG Oral Tablet") == (
        ["metformin", "sitagliptin"],
        "combination",
    )


def test_partial_mapping():
    assert classify("Unlisted 20 MG with Metformin XR") == (["metformin"], "ambiguous")
    assert classify("Metformin with Unlisted") == (["metformin"], "ambiguous")
