from normalize import ingredients, unit


def test_combinations():
    assert ingredients("24 HR MetFORMIN HCl 500 MG / Otherdrug 20 MG") == [
        "metformin",
        "otherdrug",
    ]
    assert ingredients("Acetaminophen/Hydrocodone") == ["acetaminophen", "hydrocodone"]
    assert ingredients("Mirena 52 MG Intrauterine System") == ["levonorgestrel"]


def test_units():
    assert unit("4548-4", "mg")[1] is None
    assert unit("10834-0", "g/L") == ("g/dL", 0.1)
    assert unit("33914-3", "mL/min")[1] is None


def test_reviewed_terms():
    from normalize import classify

    assert classify("hydrocodone bitartrate 10 MG") == (["hydrocodone"], "ingredient")
    assert classify("UnknownBrand 20 MG") == ([], "unresolved")
    assert classify("NewBrand / MetFORMIN XR") == (["metformin"], "ambiguous")
    assert classify("Camila 28 Day Pack") == (["norethindrone"], "brand")
