from __future__ import annotations

from fastmcp import FastMCP
from typing import Dict, Any
import random

from common.constants import TIER_STORE_COUNTS

marketing_server = FastMCP("Marketing Coordination Services")

@marketing_server.tool()
def build_marketing_plan(device_name: str, launch_date: str, demand_forecast: Dict[str, Any]) -> Dict[str, Any]:
    """
    Create marketing plan similar to LangGraph marketing_node:
    - Regional focus based on top forecast regions
    - Promotions + budget allocation + content calendar
    - Signage distribution summary
    """
    top_regions = sorted(
        demand_forecast["regional_forecast"].items(),
        key=lambda x: x[1],
        reverse=True
    )[:5]

    marketing_plan = {
        "campaign_name": f"{device_name} Launch Campaign",
        "launch_date": launch_date,
        "campaign_duration": "4 weeks",
        "budget_allocation": {
            "digital": "40%",
            "in_store": "25%",
            "social_media": "20%",
            "email": "10%",
            "pr_events": "5%"
        },
        "regional_focus": [
            {
                "region": region,
                "forecasted_demand": demand,
                "strategy": "Premium launch event" if i == 0 else "Digital-first campaign",
                "materials_status": "Ready" if random.random() > 0.2 else "In Production"
            }
            for i, (region, demand) in enumerate(top_regions)
        ],
        "key_promotions": [
            {"name": "Trade-in Bonus", "description": f"Up to $400 trade-in credit for {device_name}", "target": "upgrade customers"},
            {"name": "Launch Day Special", "description": "Free premium case with purchase", "target": "all customers"},
            {"name": "Bundle Deal", "description": "Save $10/mo with new unlimited plan", "target": "new lines"}
        ],
        "content_calendar": [
            {"week": -2, "activity": "Teaser campaign + social media buildup"},
            {"week": -1, "activity": "Pre-order promotion + email blast"},
            {"week": 0, "activity": "LAUNCH - full marketing blitz"},
            {"week": 1, "activity": "Follow-up campaign + review testimonials"}
        ],
        "signage_distribution": {
            "flagship_kits": f"{TIER_STORE_COUNTS['Flagship']} kits shipped",
            "standard_kits": f"{sum(v for k, v in TIER_STORE_COUNTS.items() if k != 'Flagship')} kits shipped",
            "digital_assets": "Deployed to all store displays"
        }
    }

    return marketing_plan

if __name__ == "__main__":
    marketing_server.run()
