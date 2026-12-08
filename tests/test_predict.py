"""Тесты доменной логики прогнозирования (без доступа к БД и сети)."""
import numpy as np
import pandas as pd
import pytest

from etl.predict import (
    MIN_HISTORY,
    backtest,
    fit_and_forecast,
    next_trading_days,
)


def _series(n: int = 250) -> pd.Series:
    """Синтетический ценовой ряд (случайное блуждание) на торговых днях."""
    idx = pd.bdate_range("2024-01-02", periods=n)
    rng = np.random.default_rng(0)
    return pd.Series(100 + np.cumsum(rng.normal(0, 1, n)), index=idx, name="close")


def test_forecast_len_and_columns():
    df = fit_and_forecast(_series(), 10, "arima")
    assert len(df) == 10
    assert set(df.columns) == {"target_date", "predicted_price", "lower", "upper"}


def test_arima_confidence_interval_brackets_forecast():
    df = fit_and_forecast(_series(), 10, "arima")
    assert df["lower"].notna().all() and df["upper"].notna().all()
    assert (df["lower"] <= df["predicted_price"]).all()
    assert (df["predicted_price"] <= df["upper"]).all()


def test_naive_has_no_confidence_interval():
    df = fit_and_forecast(_series(), 5, "naive")
    assert df["lower"].isna().all() and df["upper"].isna().all()


def test_forecast_dates_are_weekdays():
    df = fit_and_forecast(_series(), 10, "arima")
    assert (df["target_date"].dt.dayofweek < 5).all()


def test_naive_forecast_is_constant():
    s = _series()
    df = fit_and_forecast(s, 5, "naive")
    assert len(df) == 5
    assert (df["predicted_price"] == float(s.iloc[-1])).all()


def test_short_history_raises():
    with pytest.raises(ValueError):
        fit_and_forecast(_series(MIN_HISTORY - 1), 5, "arima")


def test_unknown_model_raises():
    with pytest.raises(ValueError):
        fit_and_forecast(_series(), 5, "lstm")


def test_zero_days_raises():
    with pytest.raises(ValueError):
        fit_and_forecast(_series(), 0, "arima")


def test_christmas_and_weekend_skipped():
    # 25.12.2026 — пятница, Рождество (NYSE закрыта); 26-27 — выходные
    days = next_trading_days(pd.Timestamp("2026-12-24"), 3)
    assert pd.Timestamp("2026-12-25") not in days
    assert pd.Timestamp("2026-12-26") not in days
    assert len(days) == 3


def test_backtest_metrics_shape():
    m = backtest(_series(), horizon=14, model_name="naive")
    assert set(m) == {"mae", "rmse", "mape", "naive_mae"}
    assert m["mae"] >= 0
    assert m["rmse"] >= 0
