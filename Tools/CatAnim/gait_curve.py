def periodic(keys, p):
    """keys = [(phase, value), ..] round the cycle, joined by a periodic cubic (Catmull-Rom on uneven knots)."""
    k = sorted(keys); n = len(k); p %= 1.0
    i = next((j for j in range(n) if k[j][0] > p), n) - 1
    g = lambda j: (k[j % n][0] + (j // n), k[j % n][1])
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = g(i - 1), g(i), g(i + 1), g(i + 2)
    q = p if p >= x1 else p + 1
    h = x2 - x1; t = (q - x1) / h
    m1, m2 = (y2 - y0) / (x2 - x0) * h, (y3 - y1) / (x3 - x1) * h
    t2, t3 = t * t, t * t * t
    return (2 * t3 - 3 * t2 + 1) * y1 + (t3 - 2 * t2 + t) * m1 + (-2 * t3 + 3 * t2) * y2 + (t3 - t2) * m2
