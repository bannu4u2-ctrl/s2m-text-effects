"""One time plan for picture and sound, in seconds. n = letters in the first word."""
def timeline(n):
    first = [(0, .50, 1.60, 2.20)]
    for i in range(1, n):
        a = 1.5 + 1.15 * (i - 1); late = .04 if i == n - 1 else 0
        first.append((a, a + .52, a + 1.26 + late, a + 1.86 + late))
    v = first[-1][0] + 1.17; c = v + 1.38
    return dict(first=first, second=(v, v + .6, v + 1.26, v + 1.93), third=(c, c + .6, c + 1.5, c + 2.1), turn1=(v + 1.98, 1.75), turn2=(v + 2.88, 1.35),
                revolve=(c + .4, 1.4), cam=v + 1.48, yaw=v + .88, fin=v + 4.08, settle=v + 4.28, end=round(v + 5.88, 2))
