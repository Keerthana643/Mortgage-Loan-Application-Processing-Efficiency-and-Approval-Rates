"""
forecasting.py
Forecast next-90-day application volume and approval trend.
Uses Exponential Smoothing (Holt-Winters) as the primary model (robust for
short daily series) with ARIMA as an alternative/benchmark.
"""
import pandas as pd
import numpy as np
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.arima.model import ARIMA


def build_daily_series(df: pd.DataFrame) -> pd.DataFrame:
    daily = df.groupby(df["Application_Date"].dt.date).agg(
        Application_Volume=("Application_ID", "count"),
        Approval_Rate=("Approval_Status", "mean"),
    )
    daily.index = pd.to_datetime(daily.index)
    daily = daily.asfreq("D").fillna(method="ffill")
    return daily


def forecast_exponential_smoothing(series: pd.Series, periods: int = 90):
    model = ExponentialSmoothing(
        series, trend="add", seasonal="add", seasonal_periods=7
    ).fit()
    forecast = model.forecast(periods)
    resid_std = np.std(model.resid)
    ci_lower = forecast - 1.96 * resid_std
    ci_upper = forecast + 1.96 * resid_std
    return forecast, ci_lower, ci_upper, model


def forecast_arima(series: pd.Series, periods: int = 90, order=(2, 1, 2)):
    model = ARIMA(series, order=order).fit()
    fc_result = model.get_forecast(steps=periods)
    forecast = fc_result.predicted_mean
    ci = fc_result.conf_int(alpha=0.05)
    return forecast, ci.iloc[:, 0], ci.iloc[:, 1], model


def evaluate_model(actual: pd.Series, fitted: pd.Series) -> dict:
    from sklearn.metrics import mean_absolute_error, mean_squared_error
    aligned = pd.concat([actual, fitted], axis=1).dropna()
    mae = mean_absolute_error(aligned.iloc[:, 0], aligned.iloc[:, 1])
    rmse = mean_squared_error(aligned.iloc[:, 0], aligned.iloc[:, 1], squared=False)
    return {"MAE": mae, "RMSE": rmse}


if __name__ == "__main__":
    from preprocessing import load_data, clean_data

    df = clean_data(load_data())
    daily = build_daily_series(df)

    vol_fc, vol_lo, vol_hi, vol_model = forecast_exponential_smoothing(
        daily["Application_Volume"], periods=90
    )
    approval_fc, appr_lo, appr_hi, appr_model = forecast_exponential_smoothing(
        daily["Approval_Rate"], periods=90
    )

    print("Volume forecast (head):")
    print(vol_fc.head())
    print("Approval rate forecast (head):")
    print(approval_fc.head())
