"""Where everything stands, for wide and tall pictures. Used by the fall and by the film."""
def places(size):
    if size[0] >= size[1]:
        return dict(name="land", width=8.3, height=8.3 * size[1] / size[0], mid=2.02, lens=42, eye=1.45, santa=(-2.75, -.15, 14), snowman=(2.05, -.25, -12), tree=(3.75, 1.75, 1.02), fall=((-1.55, 1.25), (-.45, 1.45)), gifts=30, sweets=64,
            posts=((-4.3, 2.6), (5.0, 4.6), (-2.6, 7.6)), houses=((-5.3, 6.4, 16, 0, 1.15), (-1.7, 10.2, 4, 1, 1.15), (2.0, 11.0, -6, 2, 1.1), (6.2, 8.2, -20, 3, 1.2)), wish_a=((-.35, 3.18, .60), (-.35, 2.36, .60)), wish_b=(-.30, 3.55, .37), year=((-.30, 2.94, .34), (-.30, 1.86, .90)))
    return dict(name="port", width=3.75, height=3.75 * size[1] / size[0], mid=2.52, lens=42, eye=1.5, santa=(-.88, -.35, 9), snowman=(1.02, -.30, -12), tree=(.18, 1.75, .92), fall=((-.95, 1.0), (-1.0, .9)), gifts=22, sweets=52,
            posts=((-2.0, 3.0), (2.3, 5.2)), houses=((-3.4, 7.2, 16, 0, 1.15), (.2, 11.2, 0, 1, 1.15), (3.6, 8.6, -18, 3, 1.2)), wish_a=((0, 4.60, .53), (0, 3.96, .315)), wish_b=((0, 5.02, .53), (0, 4.40, .315)), year=((0, 3.90, .36), (0, 3.42, .36), (0, 2.50, .74)))


def titles(W, words):
    """places (x, middle height, letter height) for titles of any length: never wider than the picture, never larger than in the film this style comes from"""
    land = W["name"] == "land"
    most = 6.5 if land else 3.35
    wish, year = words["wish"], words["year"]

    def fit(rows, spots, cells):
        return tuple((x, z, min(cap, most * cells(r) / max(r["width"], 1))) for r, (x, z, cap) in zip(rows, spots))

    first, small = W["wish_a"], W["wish_b"]
    if len(wish) == 1:                                                # one row stands between the places of two
        first = ((first[0][0], (first[0][1] + first[1][1]) / 2, first[0][2]),)
        small = small if land else ((0, 4.70, small[0][2]),)
    if land:                                                          # here the wish becomes one line
        full = sum(r["width"] for r in wish) + 10 * (len(wish) - 1)
        small = (small[0], small[1], min(small[2], most * 12 / full))
    else:
        small = fit(wish, small, lambda r: 12)
    spots = {(True, 1): ((-.30, 2.15, .90),), (True, 3): ((-.30, 3.00, .28), (-.30, 2.58, .28), (-.30, 1.74, .80)),
             (False, 1): ((0, 2.95, .80),), (False, 2): ((0, 3.62, .40), (0, 2.62, .80))}.get((land, len(year)), W["year"])
    return dict(W, wish_a=fit(wish, first, lambda r: 12), wish_b=small, year=fit(year, spots, lambda r: 13 if len(r["text"]) < 6 else 11))
