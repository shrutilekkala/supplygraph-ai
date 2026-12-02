import unittest
from app.planning.models import Scenario,SupplierOption
from app.planning.services import PlanningService

class PlanningServiceIntegrationTests(unittest.TestCase):
    def test_procurement_plan_is_independently_simulated(self):
        supplier=SupplierOption("S",1,20,10,50,5)
        case=Scenario(days=("D1","D2","D3"),origin="B",destination="A",initial_inventory={"A":0,"B":0},demand={"A":(0,20,20),"B":(0,0,0)},fixed_arrivals={"A":(0,0,0),"B":(0,0,0)},safety_stock={"A":0,"B":0},facility_capacity={"A":100,"B":100},transit_days=1,lane_daily_capacity=0,transfer_cost_cents=1,holding_cost_cents=1,lost_sale_penalty_cents=100,safety_shortfall_penalty_cents=0,supplier=supplier)
        plan=PlanningService().optimize(case)
        self.assertEqual(plan.status,"OPTIMAL")
        self.assertEqual(plan.simulation.procurement_units,40)
        self.assertEqual(plan.simulation.purchase_cost_cents,200)
        self.assertEqual(plan.simulation.total_unmet,0)

if __name__=="__main__": unittest.main()
