from __future__ import annotations

import re
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SupplierDocument(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    document_type:Literal["purchase_order_confirmation","shipment_notice"]
    order_id:str=Field(pattern=r"^PO-\d+$")
    sku:str=Field(pattern=r"^SKU-\d+$")
    quantity:int=Field(gt=0)
    date:str=Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    unit_price_cents:int|None=Field(default=None,gt=0)


def parse_supplier_document(text:str,document_type:Literal["purchase_order_confirmation","shipment_notice"])->SupplierDocument:
    if len(text)>20_000:raise ValueError("supplier document exceeds text limit")
    patterns={"order_id":r"\b(PO-\d+)\b","sku":r"\b(SKU-\d+)\b","quantity":r"(?:quantity|qty)\s*[:#]?\s*([\d,]+)","date":r"(?:delivery|ship(?:ment)?|arrival)\s*date\s*[:#]?\s*(\d{4}-\d{2}-\d{2})","price":r"(?:unit price|price)\s*[:#]?\s*\$?(\d+(?:\.\d{1,2})?)"}
    values={key:(match.group(1) if (match:=re.search(pattern,text,re.IGNORECASE)) else None) for key,pattern in patterns.items()}
    if any(values[key] is None for key in ("order_id","sku","quantity","date")):raise ValueError("supplier document is missing a required reconciliable field")
    price=None if values["price"] is None else int(Decimal(values["price"])*100)
    return SupplierDocument(document_type=document_type,order_id=values["order_id"].upper(),sku=values["sku"].upper(),quantity=int(values["quantity"].replace(",","")),date=values["date"],unit_price_cents=price)


def reconcile_document(document:SupplierDocument,expected:dict)->dict:
    discrepancies=[]
    for field in ("order_id","sku","quantity","unit_price_cents"):
        if field in expected and expected[field] is not None and getattr(document,field)!=expected[field]:discrepancies.append({"field":field,"expected":expected[field],"actual":getattr(document,field)})
    return {"status":"matched" if not discrepancies else "needs_review","document":document.model_dump(),"discrepancies":discrepancies}
