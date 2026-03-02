from __future__ import annotations

from fastmcp import FastMCP
from typing import Dict, Any, List
import json

from common.constants import REGIONS, STORE_TIERS, TIER_MULTIPLIERS
from common.sim_tools import generate_store_profiles

allocation_server = FastMCP("Inventory Allocation Services")

@allocation_server.tool()
def generate_stores() -> List[Dict[str, Any]]:
    """Generate and return store profiles (simulated) as dicts."""
    stores = generate_store_profiles()
    return [s.to_dict() for s in stores]

@allocation_server.tool()
def allocate_inventory(
    demand_forecast: Dict[str, Any],
    total_supply: int,
    min_per_store: int = 10
) -> Dict[str, Any]:
    """
    Allocate inventory across stores using the same logic as your LangGraph allocator:
    - Base allocation by regional forecast
    - Store share within region weighted by traffic * sell-through
    - Tier multipliers
    - Enforce min and capacity
    - Normalize to match supply
    - Distribute rounding remainder to highest priority stores
    """
    stores = generate_store_profiles()
    total_stores = len(stores)

    # Group stores by region and tier
    region_store_map: Dict[str, List[Any]] = {}
    for store in stores:
        region_store_map.setdefault(store.region, []).append(store)

    store_allocations: Dict[str, Any] = {}
    regional_totals = {r: 0 for r in REGIONS}

    for store in stores:
        region_demand = demand_forecast["regional_forecast"].get(store.region, 0)
        stores_in_region = len(region_store_map[store.region])

        if stores_in_region == 0:
            base = 0
        else:
            store_score = store.monthly_traffic * store.historical_sell_through
            region_scores = sum(
                s.monthly_traffic * s.historical_sell_through
                for s in region_store_map[store.region]
            )
            store_share = store_score / region_scores if region_scores > 0 else 1.0 / stores_in_region
            base = int(region_demand * store_share)

        tier_mult = TIER_MULTIPLIERS.get(store.tier, 1.0)
        adjusted = int(base * tier_mult)

        adjusted = max(min_per_store, adjusted)
        adjusted = min(adjusted, store.capacity)

        store_allocations[store.store_id] = {
            "store_id": store.store_id,
            "store_name": store.store_name,
            "region": store.region,
            "tier": store.tier,
            "total_units": adjusted,
            "source_dc": f"DC-{store.region[:3].upper()}",
            "expected_days_supply": round(adjusted / max(1, store.monthly_traffic / 30), 1),
            "priority_score": round(store.monthly_traffic * store.historical_sell_through / 1000, 2)
        }
        regional_totals[store.region] += adjusted

    # Normalize to match supply
    current_total = sum(a["total_units"] for a in store_allocations.values())
    if current_total > 0:
        scale = total_supply / current_total
        for sid in store_allocations:
            store_allocations[sid]["total_units"] = max(
                min_per_store,
                int(store_allocations[sid]["total_units"] * scale)
            )

    final_total = sum(a["total_units"] for a in store_allocations.values())
    remainder = total_supply - final_total

    if remainder != 0:
        sorted_stores = sorted(
            store_allocations.values(),
            key=lambda x: x["priority_score"],
            reverse=True
        )
        for store in sorted_stores:
            if remainder == 0:
                break
            adj = 1 if remainder > 0 else -1
            store_allocations[store["store_id"]]["total_units"] += adj
            remainder -= adj

    # Recompute totals
    regional_totals = {r: 0 for r in REGIONS}
    tier_totals = {t: 0 for t in STORE_TIERS}
    for alloc in store_allocations.values():
        regional_totals[alloc["region"]] += alloc["total_units"]
        tier_totals[alloc["tier"]] += alloc["total_units"]

    verified_total = sum(a["total_units"] for a in store_allocations.values())
    variance = abs(verified_total - total_supply) / total_supply if total_supply else 0.0
    under_allocated = [sid for sid, a in store_allocations.items() if a["total_units"] <= min_per_store]
    efficiency = 1.0 - variance

    validation = {
        "is_valid": variance < 0.005,
        "total_allocated": verified_total,
        "target_supply": total_supply,
        "variance_pct": round(variance * 100, 4),
        "efficiency": round(efficiency, 4),
        "under_allocated_count": len(under_allocated),
        "total_stores": total_stores
    }

    allocation_plan = {
        "store_allocations_summary": {
            "total_stores": total_stores,
            "total_allocated": verified_total,
            "sample_allocations": dict(list(store_allocations.items())[:10])
        },
        "regional_totals": regional_totals,
        "tier_totals": tier_totals,
        "validation": validation,
        "under_allocated_stores": under_allocated[:20],
        "methodology": "Proportional demand-weighted with tier adjustments and optimization"
    }

    return allocation_plan

@allocation_server.tool()
def validate_allocation(
    allocation_plan: Dict[str, Any],
    target_supply: int,
    max_under_allocated: int = 50
) -> Dict[str, Any]:
    """Validation gate mirroring LangGraph validate_allocation_node."""
    validation = allocation_plan.get("validation", {})
    is_valid = bool(validation.get("is_valid", False))
    under_count = int(validation.get("under_allocated_count", 0))
    variance_pct = float(validation.get("variance_pct", 100.0))

    issues = []
    if not is_valid:
        issues.append(f"Allocation variance too high: {variance_pct:.4f}%")
    if under_count > max_under_allocated:
        issues.append(f"Too many stores at minimum allocation: {under_count}")

    return {
        "is_valid": is_valid and under_count <= max_under_allocated,
        "variance_pct": variance_pct,
        "under_allocated_count": under_count,
        "issues": issues
    }

if __name__ == "__main__":
    allocation_server.run()
