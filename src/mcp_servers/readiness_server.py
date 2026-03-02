from __future__ import annotations

from fastmcp import FastMCP
from typing import Dict, Any, List

from common.constants import TIER_STORE_COUNTS
from common.sim_tools import get_training_status, get_display_status, get_staffing_schedule
from common.models import RiskFlag

readiness_server = FastMCP("Store Readiness Services")

@readiness_server.tool()
def compute_readiness_assessment(device_name: str, launch_date: str) -> Dict[str, Any]:
    """
    Compute store readiness similar to the LangGraph readiness_node:
    Dimensions:
      - TRAINING (certification rate)
      - DISPLAY (planogram/display/demo readiness)
      - STAFFING (coverage ratio)
    Weighted score:
      training 35%, display 35%, staffing 30%
    Status:
      GREEN >= 0.85, YELLOW >= 0.60, RED < 0.60
    Overall readiness:
      proportion of GREEN stores
    """
    total_stores = sum(TIER_STORE_COUNTS.values())

    training = get_training_status(device_name, total_stores)
    displays = get_display_status(total_stores)
    staffing = get_staffing_schedule(total_stores, launch_date)

    readiness: Dict[str, Any] = {}
    remediation_actions: List[Dict[str, Any]] = []
    status_counts = {"GREEN": 0, "YELLOW": 0, "RED": 0}

    for i in range(1, total_stores + 1):
        store_id = f"S{i:04d}"
        t = training.get(store_id, {})
        d = displays.get(store_id, {})
        s = staffing.get(store_id, {})

        training_score = float(t.get("certification_rate", 0.5))
        display_score = (
            (1.0 if d.get("planogram_received", False) else 0.0) +
            (1.0 if d.get("display_installed", False) else 0.0) +
            (1.0 if d.get("demo_units_ready", False) else 0.0)
        ) / 3.0
        staffing_score = min(1.0, float(s.get("coverage_ratio", 0.5)))

        overall = training_score * 0.35 + display_score * 0.35 + staffing_score * 0.30

        if overall >= 0.85:
            status = "GREEN"
        elif overall >= 0.60:
            status = "YELLOW"
        else:
            status = "RED"
        status_counts[status] += 1

        gaps = []
        if training_score < 0.80:
            gaps.append("training_incomplete")
            remediation_actions.append({
                "type": "training",
                "store_id": store_id,
                "detail": f"Training at {training_score:.0%} - need certification push",
                "priority": "high" if training_score < 0.5 else "medium"
            })
        if display_score < 0.67:
            gaps.append("display_not_ready")
            remediation_actions.append({
                "type": "work_order",
                "store_id": store_id,
                "detail": "Display setup incomplete",
                "priority": "high" if display_score < 0.34 else "medium"
            })
        if staffing_score < 0.80:
            gaps.append("understaffed")
            remediation_actions.append({
                "type": "staffing_escalation",
                "store_id": store_id,
                "detail": f"Coverage ratio: {float(s.get('coverage_ratio', 0)):.2f}",
                "priority": "high" if staffing_score < 0.5 else "medium"
            })

        readiness[store_id] = {
            "status": status,
            "overall_score": round(overall, 3),
            "training_score": round(training_score, 3),
            "display_score": round(display_score, 3),
            "staffing_score": round(staffing_score, 3),
            "gaps": gaps
        }

    overall_score = status_counts["GREEN"] / total_stores if total_stores else 0.0

    assessment = {
        "overall_score": round(overall_score, 4),
        "summary": status_counts,
        "total_stores": total_stores,
        "remediation_actions_count": len(remediation_actions),
        "high_priority_actions": len([a for a in remediation_actions if a.get("priority") == "high"]),
        "sample_red_stores": [
            {"store_id": sid, **data}
            for sid, data in list(readiness.items())[:200]
            if data["status"] == "RED"
        ][:5],
        "dimensions": {
            "avg_training": round(sum(r["training_score"] for r in readiness.values()) / total_stores, 3),
            "avg_display": round(sum(r["display_score"] for r in readiness.values()) / total_stores, 3),
            "avg_staffing": round(sum(r["staffing_score"] for r in readiness.values()) / total_stores, 3)
        },
        "remediation_actions_sample": remediation_actions[:25]
    }

    return assessment

if __name__ == "__main__":
    readiness_server.run()
