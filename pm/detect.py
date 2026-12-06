"""Anomaly detection and trend forecasting for machine sensor readings, from scratch."""
import math

def _nums(values):
    out = []
    for v in values:
        try:
            out.append(float(v))
        except (TypeError, ValueError):
            continue
    return out

def rolling_mean(xs, window):
    xs = _nums(xs)
    if window < 1 or len(xs) < window:
        return []
    return [round(sum(xs[i - window:i]) / window, 4) for i in range(window, len(xs) + 1)]

def zscores(xs):
    xs = _nums(xs)
    n = len(xs)
    if n < 2:
        return [0.0] * n
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / n)
    if not sd:
        return [0.0] * n
    return [round((x - m) / sd, 3) for x in xs]

def detect_anomalies(xs, threshold=2.5):
    """Z-score anomaly flags. Returns list of {index, value, z} for |z| >= threshold."""
    xs = _nums(xs)
    zs = zscores(xs)
    return [{"index": i, "value": xs[i], "z": zs[i]} for i in range(len(xs)) if abs(zs[i]) >= threshold]

def trend_forecast(xs, steps=5):
    """Least-squares linear trend over the series index; forecasts next `steps` points."""
    xs = _nums(xs)
    n = len(xs)
    if n < 2 or steps < 1:
        return None
    mx = (n - 1) / 2
    my = sum(xs) / n
    sxx = sum((i - mx) ** 2 for i in range(n))
    if not sxx:
        return None
    sxy = sum((i - mx) * (xs[i] - my) for i in range(n))
    slope = sxy / sxx
    intercept = my - slope * mx
    fitted = [round(slope * i + intercept, 4) for i in range(n)]
    ss_tot = sum((y - my) ** 2 for y in xs)
    ss_res = sum((y - f) ** 2 for y, f in zip(xs, fitted))
    r2 = round(1 - ss_res / ss_tot, 4) if ss_tot else 1.0
    forecast = [round(slope * (n + k) + intercept, 4) for k in range(steps)]
    return {"slope": round(slope, 6), "r_squared": r2, "fitted": fitted, "forecast": forecast}

def health_score(xs, threshold=2.5):
    """0-100 machine health: penalizes anomaly fraction and trend direction magnitude."""
    xs = _nums(xs)
    if len(xs) < 2:
        return None
    anomalies = detect_anomalies(xs, threshold)
    penalty = 100 * len(anomalies) / len(xs)
    t = trend_forecast(xs, steps=1)
    trend_penalty = 0.0
    if t and t["slope"] < 0:
        m = sum(xs) / len(xs)
        if m:
            trend_penalty = min(30.0, abs(t["slope"]) / abs(m) * 100)
    return round(max(0.0, 100.0 - penalty - trend_penalty), 1)
