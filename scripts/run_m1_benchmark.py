import json,sys
from pathlib import Path
REPO=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(REPO/"backend"))
from app.planning.forecasting import chronological_split,damped_trend_forecast,metrics,rolling_mean_forecast,seasonal_naive_forecast
from app.planning.freshretail import largest_series

def main():
    source=REPO/"data"/"raw"/"freshretailnet_train_first100.json"
    rows=json.loads(source.read_text(encoding="utf-8")); key,series=largest_series(rows); train,test=chronological_split(series,14); actual=[x.sales for x in test]
    forecasts={"seasonal_naive":seasonal_naive_forecast(train,len(test)),"rolling_mean":rolling_mean_forecast(train,len(test)),"stockout_aware_rolling_mean":rolling_mean_forecast(train,len(test),exclude_stockouts=True),"damped_trend":damped_trend_forecast(train,len(test))}
    configurations={"seasonal_naive":{"season":7},"rolling_mean":{"window":7,"exclude_stockouts":False},"stockout_aware_rolling_mean":{"window":7,"exclude_stockouts":True},"damped_trend":{"window":14,"damping":0.8,"exclude_stockouts":True}}
    report={"classification":"measured public-data benchmark","dataset":"Dingdong-Inc/FreshRetailNet-50K","sample":"first 100 training rows","series":key,"split_policy":"last 14 observations held out chronologically; only training observations are passed to forecasters; no model selection is performed","train_count":len(train),"test_count":len(test),"train_end":train[-1].day,"test_start":test[0].day,"test_actual_sum":sum(actual),"test_zero_sales_count":sum(value==0 for value in actual),"stockout_train_count":sum(x.stockout for x in train),"model_configurations":configurations,"metrics":{name:metrics(actual,prediction) for name,prediction in forecasts.items()},"zero_actual_policy":"WAPE and normalized bias are null when actual sales sum to zero; MAE and count remain defined.","limitations":["Normalized observed sales are evaluated, not latent customer demand.","This 100-row convenience sample contains only one complete evaluation series and is too small for model-selection claims.","Stockout-aware mean excludes censored days; it does not reconstruct latent demand.","High relative error is amplified by low observed test volume and may also reflect intermittency and stockout censoring."]}
    output=REPO/"evals"/"reports"/"m1-forecast-summary.json"; output.parent.mkdir(parents=True,exist_ok=True); output.write_text(json.dumps(report,indent=2),encoding="utf-8"); print(json.dumps(report,indent=2))

if __name__=="__main__": main()
