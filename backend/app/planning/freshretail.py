from __future__ import annotations

from collections import defaultdict
from datetime import date

from .forecasting import Observation

REQUIRED_FIELDS = {"city_id","store_id","product_id","dt","sale_amount","stock_hour6_22_cnt"}


def validate_rows(rows: list[dict]) -> None:
    if not rows: raise ValueError("FreshRetailNet sample is empty")
    for index,row in enumerate(rows):
        missing=REQUIRED_FIELDS-set(row)
        if missing: raise ValueError(f"row {index} missing fields: {sorted(missing)}")
        if any(type(row[key]) is not int for key in ("city_id","store_id","product_id","stock_hour6_22_cnt")):
            raise ValueError(f"row {index} has invalid identifier/stockout types")
        if type(row["sale_amount"]) not in (int,float) or row["sale_amount"] < 0:
            raise ValueError(f"row {index} has invalid sale_amount")
        date.fromisoformat(row["dt"])


def largest_series(rows: list[dict]) -> tuple[str,list[Observation]]:
    validate_rows(rows)
    groups=defaultdict(list)
    for row in rows:
        key=f'{row["city_id"]}:{row["store_id"]}:{row["product_id"]}'
        groups[key].append(Observation(row["dt"],float(row["sale_amount"]),row["stock_hour6_22_cnt"]>0))
    key=max(sorted(groups),key=lambda item:len(groups[item]))
    return key,sorted(groups[key],key=lambda item:item.day)

