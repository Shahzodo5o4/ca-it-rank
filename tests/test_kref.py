"""Kref — Nizom v5.1 §33."""

import pytest

from catrank.scoring.kref import compute_kref, percentile_linear


def test_percentile_matches_numpy_linear():
    np = pytest.importorskip("numpy")
    values = [1.0, 3.0, 7.0, 8.0, 12.0, 20.0, 21.5, 30.0, 44.0, 100.0]
    for pct in (0, 25, 50, 75, 90, 95, 99, 100):
        assert percentile_linear(sorted(values), pct) == pytest.approx(
            float(np.percentile(values, pct))
        )


def test_percentile_single_value():
    assert percentile_linear([5.0], 95) == 5.0


def test_kref_uses_p95_when_league_is_large():
    # §33 a): 20 or more institutions -> 95th percentile.
    values = [float(i) for i in range(1, 21)]
    res = compute_kref(values)
    assert res.method == "p95"
    assert res.n == 20
    # p95 of 1..20 with linear interpolation is 19.05, well below the maximum.
    assert res.value == pytest.approx(19.05)
    assert res.value < max(values), "Kref must never be the maximum (§33)"


def test_kref_uses_top3_mean_when_league_is_small():
    # §33 b): fewer than 20 -> arithmetic mean of the three highest.
    values = [1.0, 2.0, 3.0, 10.0, 20.0, 30.0]
    res = compute_kref(values)
    assert res.method == "top3_mean"
    assert res.value == pytest.approx((10.0 + 20.0 + 30.0) / 3)


def test_kref_undefined_below_minimum_league_size():
    # §33 c): fewer than 6 -> no Kref, indicator deactivated.
    res = compute_kref([1.0, 2.0, 3.0, 4.0, 5.0])
    assert res.value is None
    assert res.method == "insufficient"
    assert "§33 c)" in res.detail


def test_outlier_does_not_collapse_the_league():
    """The whole point of §33: one extreme value must not depress everyone."""
    normal = [float(i) for i in range(1, 21)]
    with_outlier = normal[:-1] + [10_000.0]
    a = compute_kref(normal).value
    b = compute_kref(with_outlier).value
    # A 500x outlier moves Kref by less than a factor of 30, whereas using the
    # maximum would move it by a factor of 500.
    assert b / a < 30
    assert b < 10_000.0


def test_boundary_exactly_twenty_uses_percentile():
    assert compute_kref([float(i) for i in range(20)]).method == "p95"
    assert compute_kref([float(i) for i in range(19)]).method == "top3_mean"
