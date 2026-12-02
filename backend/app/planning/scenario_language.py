from __future__ import annotations

import re
from dataclasses import replace

from pydantic import BaseModel, ConfigDict, Field

from .multi_echelon import NetworkScenario


class NaturalLanguageScenario(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    demand_percent:int=Field(default=100,ge=50,le=200)
    supplier_delay_days:int=Field(default=0,ge=0,le=14)
    use_alternative_factory:bool=False
    redistribute_inventory:bool=False
    objective:str="total_landed_cost"


def parse_scenario_request(text:str)->NaturalLanguageScenario:
    clean=" ".join(text.lower().split())
    if not clean or len(clean)>500:raise ValueError("scenario request must be concise and non-empty")
    supported=any(term in clean for term in ("demand","supplier","factory","inventory","redistribut","landed cost","plan"))
    if not supported:raise ValueError("unsupported scenario request; specify demand, delay, factory, redistribution, or landed cost")
    percents=re.findall(r"(?:increase(?:s|d)?|rises?|up)\s+(?:by\s+)?(\d{1,3})\s*%",clean)
    day_words={"one":1,"two":2,"three":3,"four":4,"five":5,"six":6,"seven":7,"eight":8,"nine":9,"ten":10,"eleven":11,"twelve":12,"thirteen":13,"fourteen":14}
    day_tokens=re.findall(r"(?:delay|delayed)\s+(?:by\s+)?(\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen)\s+days?",clean)
    days=[str(day_words.get(token,int(token) if token.isdigit() else 0)) for token in day_tokens]
    if len(set(percents))>1 or len(set(days))>1:raise ValueError("ambiguous scenario request contains conflicting values")
    demand_percent=100+(int(percents[0]) if percents else 0)
    delay=int(days[0]) if days else 0
    return NaturalLanguageScenario(demand_percent=demand_percent,supplier_delay_days=delay,
        use_alternative_factory="another factory" in clean or "alternative factory" in clean,
        redistribute_inventory="redistribut" in clean or "between warehouses" in clean,
        objective="total_landed_cost")


def apply_scenario(base:NetworkScenario,parameters:NaturalLanguageScenario)->NetworkScenario:
    scale=parameters.demand_percent/100
    demand={key:tuple(round(value*scale) for value in values) for key,values in base.demand.items()}
    options=tuple(replace(option,lead_days=option.lead_days+(parameters.supplier_delay_days if option.source_id=="FACTORY-A" else 0)) for option in base.supply_options)
    return replace(base,scenario_id=f"{base.scenario_id}-nl-{parameters.demand_percent}-{parameters.supplier_delay_days}",demand=demand,supply_options=options)
