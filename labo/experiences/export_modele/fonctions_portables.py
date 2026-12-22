"""Jumeau Python de FonctionsPortables.mqh : les memes operations, dans le meme ordre (egalite au bit pres avec MQL5)."""
from __future__ import annotations

import math

import numpy as np
from numba import njit


@njit(error_model="numpy")
def puissance2(k):
    base, res = (0.5 if k < 0 else 2.0), 1.0
    n = -k if k < 0 else k
    while n > 0:
        if n & 1:
            res *= base
        n >>= 1
        if n > 0:
            base *= base
    return res


@njit(error_model="numpy")
def exp_portable(x):
    if x != x:
        return x
    if x > 709.782712893384:
        return np.inf
    if x < -745.1332191019411:
        return 0.0
    kd = math.floor(x * 1.4426950408889634 + 0.5) * 1.0
    haut = x - kd * 0.6931471803691238
    bas = kd * 1.9082149292705877e-10
    r = haut - bas
    t = r * r
    c = r - t * (0.16666666666666602 + t * (-0.0027777777777015593 + t * (6.613756321437934e-05
                 + t * (-1.6533902205465252e-06 + t * 4.1381367970572385e-08))))
    y = 1.0 - ((bas - (r * c) / (2.0 - c)) - haut)
    k = int(kd)
    k1 = -((-k) // 2) if k < 0 else k // 2          # division entiere vers zero, comme en MQL5
    return y * puissance2(k1) * puissance2(k - k1)


@njit(error_model="numpy")
def log_portable(v):
    if v != v:
        return v
    if v <= 0.0:
        return -np.inf if v == 0.0 else np.nan
    if v == np.inf:
        return v
    m, k = math.frexp(v)                            # exact : v = m * 2^k, m entre 0.5 et 1
    if m < 0.7071067811865476:
        m = m * 2.0
        k -= 1
    f = m - 1.0
    s = f / (2.0 + f)
    z = s * s
    w = z * z
    t1 = w * (0.3999999999940942 + w * (0.22222198432149784 + w * 0.15313837699209373))
    t2 = z * (0.6666666666666735 + w * (0.2857142874366239 + w * (0.1818357216161805 + w * 0.14798198605116586)))
    r = t2 + t1
    h = 0.5 * f * f
    kd = float(k)
    return kd * 0.6931471803691238 - ((h - (s * (h + r) + kd * 1.9082149292705877e-10)) - f)


@njit(error_model="numpy")
def exp_tableau(x):
    s = np.empty_like(x)
    for i in range(x.size):
        s[i] = exp_portable(x[i])
    return s


@njit(error_model="numpy")
def log_tableau(x):
    s = np.empty_like(x)
    for i in range(x.size):
        s[i] = log_portable(x[i])
    return s


@njit(error_model="numpy")
def probabilite(score, sigmoide):
    s = np.empty_like(score)
    for i in range(score.size):
        s[i] = 1.0 / (1.0 + exp_portable(-sigmoide * score[i]))
    return s
