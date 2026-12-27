"""Single release threshold for counts, partitions, reports and catalog terms."""

MINIMUM = 10


def visible(n, total):
    return n >= MINIMUM and (total == n or total - n >= MINIMUM)
