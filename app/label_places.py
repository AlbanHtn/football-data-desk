"""Choose on which side of its point each name goes, so that names stay readable on a map."""

GAP = 10
LINE = 14
LETTER = 6.6
SIDES = {"right": (1, 0), "left": (-1, 0), "above": (0, -1), "below": (0, 1)}


def box(x: float, y: float, name: str, side: str) -> tuple[float, float, float, float]:
    across, down = SIDES[side]
    width = LETTER * len(name)
    middle_x, middle_y = x + across * (GAP + width / 2), y + down * (GAP + LINE / 2)
    return middle_x - width / 2, middle_y - LINE / 2, middle_x + width / 2, middle_y + LINE / 2


def overlap(a: tuple, b: tuple) -> float:
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


def sides(points: dict[str, tuple[float, float]], width: float) -> dict[str, str]:
    """Take the points from left to right and keep the side that covers the least."""
    taken = [(x - 7, y - 7, x + 7, y + 7) for x, y in points.values()]
    chosen = {}
    for name, (x, y) in sorted(points.items(), key=lambda item: item[1]):

        def cost(side, name=name, x=x, y=y):
            label = box(x, y, name, side)
            outside = max(0, -label[0]) + max(0, label[2] - width)
            return sum(overlap(label, other) for other in taken) + LINE * outside

        chosen[name] = min(SIDES, key=cost)
        taken.append(box(x, y, name, chosen[name]))
    return chosen
