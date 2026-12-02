import unittest

from app.planning.baselines import do_nothing
from app.planning.forecasting import Observation, chronological_split, metrics, seasonal_naive_forecast
from app.planning.models import PlanningError, ProcurementAction, Scenario, SupplierOption, TransferAction
from app.planning.optimizer import optimize
from app.planning.simulator import simulate
from app.planning.freshretail import largest_series, validate_rows
from app.planning.services import ForecastRequest,ForecastingService,PlanningService


def scenario(**overrides):
    values = dict(days=("D1","D2","D3"), origin="W-B", destination="W-A",
        initial_inventory={"W-A":20,"W-B":100}, demand={"W-A":(30,30,30),"W-B":(10,10,10)},
        fixed_arrivals={"W-A":(0,0,0),"W-B":(0,0,0)}, safety_stock={"W-A":0,"W-B":0},
        facility_capacity={"W-A":1000,"W-B":1000}, transit_days=1, lane_daily_capacity=50,
        transfer_cost_cents=1, holding_cost_cents=0, lost_sale_penalty_cents=100,
        safety_shortfall_penalty_cents=0)
    values.update(overrides)
    return Scenario(**values)


class PlanningTests(unittest.TestCase):
    def test_golden_expected_results(self):
        baseline = do_nothing(scenario()).simulation
        self.assertEqual((baseline.total_unmet, baseline.objective_cents), (70, 7000))
        plan = optimize(scenario())
        self.assertEqual(plan.status, "OPTIMAL")
        self.assertEqual((plan.simulation.transfer_units, plan.simulation.total_unmet, plan.simulation.objective_cents), (60,10,1060))
        components = plan.simulation
        recalculated = sum((components.purchase_cost_cents, components.transfer_cost_cents,
            components.holding_cost_cents, components.lost_sale_cost_cents,
            components.safety_shortfall_cost_cents))
        self.assertEqual(recalculated, plan.simulation.objective_cents)
        self.assertEqual((plan.objective_bound_cents, plan.optimality_gap), (1060, 0.0))
        self.assertIsNotNone(plan.solver_runtime_seconds)

    def test_conservation_and_lane_capacity(self):
        case = scenario(); result = simulate(case, (TransferAction(0,30),TransferAction(1,30)))
        self.assertEqual(sum(case.initial_inventory.values()), result.total_served + result.ending_inventory)
        with self.assertRaisesRegex(PlanningError, "lane daily capacity"):
            simulate(case, (TransferAction(0,51),))

    def test_moq_pack_and_horizon(self):
        case = scenario(supplier=SupplierOption("S",1,20,10,50,5))
        with self.assertRaisesRegex(PlanningError, "MOQ or pack"):
            simulate(case, procurements=(ProcurementAction(0,15),))
        with self.assertRaisesRegex(PlanningError, "beyond the horizon"):
            simulate(case, procurements=(ProcurementAction(2,20),))

    def test_aggregated_actions_cannot_bypass_capacity(self):
        case = scenario()
        with self.assertRaisesRegex(PlanningError, "lane daily capacity"):
            simulate(case, (TransferAction(0,30), TransferAction(0,30)))
        supplied = scenario(supplier=SupplierOption("S",1,20,10,50,5))
        with self.assertRaisesRegex(PlanningError, "supplier daily capacity"):
            simulate(supplied, procurements=(ProcurementAction(0,30),ProcurementAction(0,30)))

    def test_infeasible_service_and_zero_demand(self):
        impossible = scenario(initial_inventory={"W-A":0,"W-B":0}, lane_daily_capacity=0)
        self.assertEqual(optimize(impossible, minimum_fill_rate=1).status, "INFEASIBLE")
        empty = scenario(demand={"W-A":(0,0,0),"W-B":(0,0,0)})
        self.assertIsNone(simulate(empty).fill_rate)

    def test_chronological_forecast_and_metrics(self):
        history=[Observation(f"2026-01-{day:02d}",float(day)) for day in range(1,22)]
        train,test=chronological_split(history,7)
        self.assertLess(train[-1].day,test[0].day)
        self.assertEqual(seasonal_naive_forecast(train,7),[x.sales for x in train[-7:]])
        self.assertEqual(metrics([1,2],[1,4])["mae"],1)
        zero = metrics([0,0],[0,1])
        self.assertEqual((zero["mae"], zero["count"]), (.5, 2))
        self.assertIsNone(zero["wape"])
        self.assertIsNone(zero["bias"])

    def test_freshretail_schema_and_series(self):
        rows=[{"city_id":0,"store_id":1,"product_id":2,"dt":"2026-01-01","sale_amount":1.5,"stock_hour6_22_cnt":2}]
        key,series=largest_series(rows)
        self.assertEqual((key,series[0].stockout),("0:1:2",True))
        with self.assertRaises(ValueError): validate_rows([{**rows[0],"sale_amount":-1}])

    def test_typed_service_interfaces(self):
        history=tuple(Observation(f"2026-01-{day:02d}",float(day)) for day in range(1,15))
        response=ForecastingService().forecast(ForecastRequest(history,2,"seasonal_naive"))
        self.assertEqual(len(response.values),2)
        self.assertEqual(PlanningService().optimize(scenario()).status,"OPTIMAL")


if __name__ == "__main__": unittest.main()
