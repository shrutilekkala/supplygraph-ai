from __future__ import annotations
from dataclasses import dataclass
from typing import Literal
from .forecasting import Observation,damped_trend_forecast,metrics,rolling_mean_forecast,seasonal_naive_forecast
from .models import PlanResult,Scenario
from .optimizer import optimize
from .simulator import SimulationResult,simulate

ForecastMethod=Literal["seasonal_naive","rolling_mean","stockout_aware_mean","damped_trend"]

@dataclass(frozen=True)
class ForecastRequest:
    history: tuple[Observation,...]
    horizon: int
    method: ForecastMethod

@dataclass(frozen=True)
class ForecastResponse:
    method: ForecastMethod
    values: tuple[float,...]

class ForecastingService:
    def forecast(self,request:ForecastRequest)->ForecastResponse:
        history=list(request.history)
        methods={"seasonal_naive":lambda:seasonal_naive_forecast(history,request.horizon),"rolling_mean":lambda:rolling_mean_forecast(history,request.horizon),"stockout_aware_mean":lambda:rolling_mean_forecast(history,request.horizon,exclude_stockouts=True),"damped_trend":lambda:damped_trend_forecast(history,request.horizon)}
        return ForecastResponse(request.method,tuple(methods[request.method]()))

    def evaluate(self,actual:list[float],predicted:list[float])->dict[str,float|int|None]:
        return metrics(actual,predicted)

class PlanningService:
    def simulate(self,scenario:Scenario)->SimulationResult:
        return simulate(scenario)

    def optimize(self,scenario:Scenario,minimum_fill_rate:float|None=None)->PlanResult:
        return optimize(scenario,minimum_fill_rate=minimum_fill_rate)
