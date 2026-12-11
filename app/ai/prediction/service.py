"""Time-series forecasting and anomaly detection powered by Prophet and IsolationForest."""

import numpy as np
import pandas as pd
from prophet import Prophet
from sklearn.ensemble import IsolationForest


class PredictionService:
    """Forecasts future time-series values and detects statistical anomalies."""

    def __init__(self):
        self.anomaly_detector = IsolationForest(contamination=0.1, random_state=42)

    async def forecast(self, time_series_data: list, periods: int = 30, interval_width: float = 0.95):
        if len(time_series_data) < 2:
            return {"status": "error", "error": "At least 2 data points are required for forecasting."}

        df = pd.DataFrame(time_series_data)
        df["ds"] = pd.to_datetime(df["ds"])
        df["y"] = pd.to_numeric(df["y"])
        df = df.sort_values("ds").reset_index(drop=True)

        try:
            model = Prophet(daily_seasonality=False, interval_width=interval_width)
            model.fit(df[["ds", "y"]])
            future = model.make_future_dataframe(periods=periods)
            forecast_df = model.predict(future)
            tail_df = forecast_df[["ds", "yhat", "yhat_lower", "yhat_upper"]].tail(periods).copy()
            tail_df["ds"] = tail_df["ds"].dt.strftime("%Y-%m-%d")
            engine_used = "prophet"
        except Exception:
            # Lightweight linear regression fallback if Prophet backend fails on edge inputs
            z_map = {0.80: 1.28, 0.95: 1.96, 0.99: 2.58}
            z_score = z_map.get(round(interval_width, 2), 1.96)
            x = np.arange(len(df), dtype=float)
            slope, intercept = np.polyfit(x, df["y"].values, 1)
            residual_std = float(np.std(df["y"].values - (slope * x + intercept)) or 1.0)
            last_date = df["ds"].iloc[-1]
            future_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=periods, freq="D")
            future_x = np.arange(len(df), len(df) + periods, dtype=float)
            yhat = slope * future_x + intercept
            tail_df = pd.DataFrame(
                {
                    "ds": future_dates.strftime("%Y-%m-%d"),
                    "yhat": yhat,
                    "yhat_lower": yhat - z_score * residual_std,
                    "yhat_upper": yhat + z_score * residual_std,
                }
            )
            engine_used = "linear-fallback"

        return {
            "status": "success",
            "engine": engine_used,
            "forecast": tail_df.to_dict(orient="records"),
        }

    async def detect_anomalies(self, data: list):
        if len(data) < 3:
            return {"status": "success", "anomalies": []}

        df = pd.DataFrame(data, columns=["value"])
        preds = self.anomaly_detector.fit_predict(df)

        anomalies = [
            {"index": i, "value": float(data[i])}
            for i, pred in enumerate(preds)
            if pred == -1
        ]
        return {"status": "success", "anomalies": anomalies}
