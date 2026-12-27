"""Approved researcher choices. Restart the server after edits."""

AGES = sorted({0, 18, 42, *range(20, 121, 5)})
WINDOWS = [0, 30, 60, 90, 180, 365]
DEFAULT = [
    0,
    1,
    2,
    3,
    4,
    5,
    10,
    15,
    20,
    25,
    30,
    40,
    50,
    60,
    70,
    80,
    90,
    100,
    110,
    120,
    130,
    140,
    150,
    160,
    180,
    200,
    250,
    300,
    400,
    500,
    1000,
]
BY_LAB = {
    "4548-4": [4, 4.5, 5, 5.5, 5.7, 6, 6.5, 7, 7.5, 8, 8.5, 9, 9.5, 10, 11, 12, 13, 14],
    "39156-5": sorted({*DEFAULT, 27.5}),  # BMI
    "13457-7": sorted({*DEFAULT, 135}),  # Calculated LDL
    "18262-6": sorted({*DEFAULT, 135}),  # Direct LDL
}


def steps(lab):
    return BY_LAB.get(lab, DEFAULT)
