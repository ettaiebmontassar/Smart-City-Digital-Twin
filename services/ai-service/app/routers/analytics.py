from fastapi import APIRouter, Depends, HTTPException, Query

from ..ml import anomaly, failure, forecasting
from ..schemas import ForecastOut
from ..security import require_role

router = APIRouter(prefix="/analytics", tags=["analytics"])

# Analysts and above may consume predictive analytics.
_analyst = require_role("analyst")


@router.get("/forecast/traffic", response_model=ForecastOut)
def forecast_traffic(district: str | None = None, horizon_hours: int = Query(24, le=72),
                     user: dict = Depends(_analyst)):
    return forecasting.forecast("traffic", district, horizon_hours)


@router.get("/forecast/pollution", response_model=ForecastOut)
def forecast_pollution(district: str | None = None, horizon_hours: int = Query(24, le=72),
                       user: dict = Depends(_analyst)):
    return forecasting.forecast("airquality", district, horizon_hours)


@router.get("/forecast/energy", response_model=ForecastOut)
def forecast_energy(district: str | None = None, horizon_hours: int = Query(24, le=72),
                    user: dict = Depends(_analyst)):
    return forecasting.forecast("energy", district, horizon_hours)


@router.get("/forecast/{sensor_type}", response_model=ForecastOut)
def forecast_generic(sensor_type: str, district: str | None = None,
                     horizon_hours: int = Query(24, le=72), user: dict = Depends(_analyst)):
    return forecasting.forecast(sensor_type, district, horizon_hours)


@router.get("/anomalies")
def anomalies(sensor_type: str = Query(..., description="e.g. airquality, energy, water"),
              window_minutes: int = Query(30, le=240), user: dict = Depends(_analyst)):
    return {"sensor_type": sensor_type,
            "anomalies": anomaly.detect(sensor_type, window_minutes)}


@router.get("/failures")
def failures(limit: int = Query(25, le=200), user: dict = Depends(_analyst)):
    return {"at_risk_devices": failure.predict(limit)}
