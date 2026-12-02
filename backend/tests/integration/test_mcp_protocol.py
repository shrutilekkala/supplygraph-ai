import anyio,json
from mcp.shared.memory import create_connected_server_and_client_session
from app.tools.mcp_server import mcp

def test_real_mcp_client_server_invocation():
    async def run():
        async with create_connected_server_and_client_session(mcp) as session:
            tools=await session.list_tools();assert {x.name for x in tools.tools}>={"get_purchase_order","optimize_transfer"}
            result=await session.call_tool("get_purchase_order",{"po_id":"PO-1042"});assert result.isError is False;assert json.loads(result.content[0].text)["id"]=="PO-1042"
            optimized=await session.call_tool("optimize_transfer",{"demand_units":90,"lane_capacity":50});assert optimized.isError is False;assert json.loads(optimized.content[0].text)["status"] in {"OPTIMAL","FEASIBLE"}
    anyio.run(run)
