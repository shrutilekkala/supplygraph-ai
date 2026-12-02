# SupplyGraph AI technical demo

1. Open the control tower and explain that dashboard KPIs come from measured reports or persisted workflow state.
2. In **Supplier inbox**, replay a disruption and show validated extraction, agent traces, and the generated replenishment decision.
3. In **AI planner**, submit: “Demand increases by 30% and Factory A is delayed by seven days. Compare alternate factory landed cost and redistribute inventory.”
4. Review the typed scenario parameters, solver status, cost, service level, and constraint validation.
5. Create a governed network plan. In **Approvals**, show its snapshot and exact plan hash, approve it, then execute it.
6. In **Orders**, show the persistent receipt and operational records for procurement, production, transfers, and shipment booking.
7. In **Evaluations**, compare forecast and policy baselines, then open the tracked JSON reports to discuss raw model outputs, failures, latency, solver bounds, and dataset provenance.
8. Close by explaining the safety boundary: model output proposes typed actions; validation, optimization, snapshot approval, and idempotent execution control what can be applied.
