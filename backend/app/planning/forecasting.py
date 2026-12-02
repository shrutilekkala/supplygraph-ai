from dataclasses import dataclass
from math import isfinite

@dataclass(frozen=True)
class Observation:
    day: str
    sales: float
    stockout: bool = False

def chronological_split(values, test_days):
    if test_days <= 0 or len(values) <= test_days: raise ValueError("invalid chronological split")
    ordered = sorted(values, key=lambda x: x.day)
    return ordered[:-test_days], ordered[-test_days:]

def rolling_mean_forecast(train, horizon, window=7, exclude_stockouts=False):
    values = [x.sales for x in train if not (exclude_stockouts and x.stockout)]
    if not values or horizon < 0 or window <= 0: raise ValueError("invalid forecast input")
    mean = sum(values[-window:]) / len(values[-window:])
    return [mean] * horizon

def seasonal_naive_forecast(train, horizon, season=7):
    if season <= 0 or len(train) < season: raise ValueError("insufficient seasonal history")
    pattern = [x.sales for x in train[-season:]]
    return [pattern[i % season] for i in range(horizon)]

def damped_trend_forecast(train, horizon, window=14, damping=.8):
    values = [x.sales for x in train[-window:] if not x.stockout]
    if len(values) < 2 or not 0 <= damping <= 1: raise ValueError("invalid trend input")
    xm, ym = (len(values)-1)/2, sum(values)/len(values)
    slope = sum((x-xm)*(y-ym) for x,y in enumerate(values)) / sum((x-xm)**2 for x in range(len(values)))
    return [max(0., ym + slope*sum(damping**p for p in range(1, step+1))) for step in range(1, horizon+1)]

def metrics(actual, predicted):
    if not actual or len(actual) != len(predicted): raise ValueError("vectors must be equal and non-empty")
    if any(not isfinite(x) or x < 0 for x in [*actual, *predicted]): raise ValueError("values must be finite and nonnegative")
    errors = [p-a for a,p in zip(actual,predicted,strict=True)]; total=sum(actual)
    return {"mae":sum(map(abs,errors))/len(errors),"wape":None if total==0 else sum(map(abs,errors))/total,"bias":None if total==0 else sum(errors)/total,"count":len(actual)}
