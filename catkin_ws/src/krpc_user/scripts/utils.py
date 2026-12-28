def pairwise(iterable):
    # Equivalent to itertools.pairwise (Python 3.10+)
    items = list(iterable)
    return zip(items, items[1:])
