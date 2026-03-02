from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Dict, Any, List

from fastmcp import Client

from common.models import RiskFlag
from mcp_servers.forecast_server import forecast_server
from mcp_servers.allocation_server import allocation_server
from mcp_servers.readiness_server import readiness_server
from mcp_servers.marketing_server import marketing_server
from mcp_servers.reporting_server import reporting_server

DEMAND_SUPPLY_THRESHOLD = 1.15
MIN_CONFIDENCE = 0.75
MIN_READY = 0.80
MAX_ITERATIONS = 10

async def run_launch_plan(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    MCP-native coordinator replacing LangGraph supervisor/edges.
    Calls into 5 MCP domain servers and preserves original validation loops:
      - If demand > supply*1.15, re-forecast with constrain_to_supply=True
      - If allocation invalid, retry allocation
      - If readiness < 0.80, raise HIGH risk flag
    """
    launch_id = payload.get("launch_id") or f"LAUNCH-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    payload = {**payload, "launch_id": launch_id}

    risk_flags: List[Dict[str, Any]] = []
    iteration = 0

    forecast_client = Client(forecast_server)
    alloc_client = Client(allocation_server)
    ready_client = Client(readiness_server)
    mkt_client = Client(marketing_server)
    rep_client = Client(reporting_server)

    async with forecast_client, alloc_client, ready_client, mkt_client, rep_client:
        constrained = False
        allocation_plan = None

        while iteration < MAX_ITERATIONS:
            iteration += 1

            # 1) Forecast (optionally constrained)
            fc = await forecast_client.call_tool("generate_demand_forecast", {
                "device_name": payload["device_name"],
                "device_family": payload["device_family"],
                "launch_date": payload["launch_date"],
                "total_supply": payload["total_supply"],
                "sku_breakdown": payload["sku_breakdown"],
                "constrain_to_supply": constrained
            })
            forecast = fc.data
            demand = forecast["national_total"]
            supply = payload["total_supply"]
            ratio = (demand / supply) if supply else 0.0

            # 2) Forecast validation
            if ratio > DEMAND_SUPPLY_THRESHOLD and not constrained:
                overshoot = (ratio - 1.0) * 100
                risk_flags.append(RiskFlag(
                    level="MEDIUM",
                    category="forecast",
                    message=f"Demand ({demand:,}) exceeds supply ({supply:,}) by {overshoot:.1f}%. Re-forecasting with supply constraint.",
                    remediation="Review supply plan or validate demand assumptions."
                ).to_dict())
                constrained = True
                continue

            if float(forecast["confidence_score"]) < MIN_CONFIDENCE:
                risk_flags.append(RiskFlag(
                    level="MEDIUM",
                    category="forecast",
                    message=f"Forecast confidence below threshold: {float(forecast['confidence_score']):.1%}",
                    remediation="Proceed with caution; human review recommended."
                ).to_dict())

            # 3) Allocation (+ validation retry loop)
            ap = await alloc_client.call_tool("allocate_inventory", {
                "demand_forecast": forecast,
                "total_supply": payload["total_supply"],
                "min_per_store": 10
            })
            allocation_plan = ap.data

            av = await alloc_client.call_tool("validate_allocation", {
                "allocation_plan": allocation_plan,
                "target_supply": payload["total_supply"],
                "max_under_allocated": 50
            })
            alloc_val = av.data

            if not bool(alloc_val.get("is_valid", False)):
                # retry allocation (like LangGraph loop) if we have iterations left
                risk_flags.append(RiskFlag(
                    level="LOW",
                    category="allocation",
                    message=f"Allocation validation issue on iter {iteration}: {', '.join(alloc_val.get('issues', []))}",
                    remediation="Retrying allocation with same parameters."
                ).to_dict())
                if iteration < MAX_ITERATIONS:
                    continue
                risk_flags.append(RiskFlag(
                    level="HIGH",
                    category="allocation",
                    message="Allocation failed validation after max retries.",
                    remediation="Manual review required."
                ).to_dict())

            if int(allocation_plan.get("validation", {}).get("under_allocated_count", 0)) > 50:
                risk_flags.append(RiskFlag(
                    level="MEDIUM",
                    category="allocation",
                    message=f"{allocation_plan['validation']['under_allocated_count']} stores at minimum allocation",
                    remediation="Review store tier assignments and regional demand weights."
                ).to_dict())

            # 4) Readiness
            rd = await ready_client.call_tool("compute_readiness_assessment", {
                "device_name": payload["device_name"],
                "launch_date": payload["launch_date"]
            })
            readiness = rd.data

            if float(readiness["overall_score"]) < MIN_READY:
                risk_flags.append(RiskFlag(
                    level="HIGH",
                    category="readiness",
                    message=f"Store readiness at {float(readiness['overall_score']):.1%}, below {MIN_READY:.0%} threshold",
                    remediation=f"{int(readiness.get('remediation_actions_count', 0))} remediation actions created"
                ).to_dict())

            # 5) Marketing
            mk = await mkt_client.call_tool("build_marketing_plan", {
                "device_name": payload["device_name"],
                "launch_date": payload["launch_date"],
                "demand_forecast": forecast
            })
            marketing = mk.data

            # 6) Reporting
            rep = await rep_client.call_tool("generate_launch_report", {
                "launch_id": launch_id,
                "device_name": payload["device_name"],
                "launch_date": payload["launch_date"],
                "total_supply": payload["total_supply"],
                "demand_forecast": forecast,
                "allocation_plan": allocation_plan,
                "readiness_assessment": readiness,
                "marketing_plan": marketing,
                "risk_flags": risk_flags
            })
            report_out = rep.data

            return {
                "launch_id": launch_id,
                "iterations": iteration,
                "forecast": forecast,
                "allocation_plan": allocation_plan,
                "readiness_assessment": readiness,
                "marketing_plan": marketing,
                "risk_flags": risk_flags,
                "final_report": report_out["final_report"],
                "overall_status": report_out.get("overall_status")
            }

        # Safety valve
        risk_flags.append(RiskFlag(
            level="HIGH",
            category="workflow",
            message=f"Max iterations ({MAX_ITERATIONS}) reached without generating a final report.",
            remediation="Manual review required."
        ).to_dict())
        return {"launch_id": launch_id, "iterations": iteration, "risk_flags": risk_flags}

def run_sample():
    payload = {
        "device_name": "iPhone 16 Pro",
        "device_family": "iPhone",
        "launch_date": "2024-09-20",
        "total_supply": 2_500_000,
        "sku_breakdown": {
            "iPhone 16 Pro 128GB Black": 400_000,
            "iPhone 16 Pro 128GB White": 350_000,
            "iPhone 16 Pro 256GB Black": 500_000,
            "iPhone 16 Pro 256GB White": 450_000,
            "iPhone 16 Pro 512GB Black": 300_000,
            "iPhone 16 Pro 512GB White": 250_000,
            "iPhone 16 Pro 1TB Black": 150_000,
            "iPhone 16 Pro 1TB White": 100_000,
        }
    }
    out = asyncio.run(run_launch_plan(payload))
    print(out.get("final_report", "No report generated"))
    return out

if __name__ == "__main__":
    run_sample()
