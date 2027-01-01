"""Fits a railway-like line through digitised points.

The curvature is made piecewise linear (straight, transition curve, circular arc) by an L1 penalty on the
fourth difference of the position, solved by reweighted least squares.
"""
import numpy as np
from scipy.sparse import diags, eye
from scipy.sparse.linalg import splu
from shapely.geometry import LineString


def resample(pts, step):
    L = LineString(pts)
    n = max(2, int(round(L.length / step)))
    return np.array([L.interpolate(i / n, normalized=True).coords[0] for i in range(n + 1)]), L.length / n


def diff(n, k):
    c = [1.0]
    for _ in range(k):
        c = [a - b for a, b in zip([0] + c, c + [0])]
    return diags([np.full(n - k, v) for v in c], range(k + 1), shape=(n - k, n)).tocsc()


def fit(pts, step=5.0, lam=2e4, iters=30, pins=None, eps=1e-9, w=None, even=False):
    """pins: {index: (x, y)} fixed points. even: the points lie `step` apart already.
    Returns the fitted points at about `step` spacing."""
    q, h = (np.array(pts, float), step) if even else resample(pts, step)
    n = len(q)
    if n < 6:
        return q, h
    W = np.ones(n) if w is None else w
    b = q.copy()
    for i, p in (pins or {}).items():
        W[i % n] = 1e7
        b[i % n] = p
    D = diff(n, 4) / h ** 3
    r = np.ones(D.shape[0])
    x = b.copy()
    for k in range(iters):
        A = (diags(W) + lam * D.T @ diags(r) @ D).tocsc()
        x = splu(A).solve(W[:, None] * b)
        g = np.linalg.norm(D @ x, axis=1)
        r = 1 / np.sqrt(g ** 2 + eps ** 2)
        r /= 1e6
    return x, h


def curvature(x, h):
    d1 = np.gradient(x, axis=0) / h
    d2 = np.gradient(d1, axis=0) / h
    return (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.maximum(1e-9, (d1 ** 2).sum(1)) ** 1.5
