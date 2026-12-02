from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

RunStatus = Literal["RECEIVED","EXTRACTED","NEEDS_REVIEW","RECONCILED","PLANNED","VALIDATED","AWAITING_APPROVAL","APPROVED","EXECUTED","FAILED"]

class SupplierEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    event_id: str = Field(min_length=1, max_length=128)
    source: Literal["fixture-provider-replay"]
    payload: str = Field(min_length=1, max_length=4000)

class ApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    plan_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    snapshot_version: int = Field(gt=0)
    approved_by: str = Field(min_length=1, max_length=128)

class RunView(BaseModel):
    run_id: str
    event_id: str
    status: RunStatus
    snapshot_version: int | None = None
    plan_hash: str | None = None
    error: str | None = None
    receipt_id: str | None = None
