from __future__ import annotations

from fastmcp import FastMCP
from typing import Dict
import json

from common.constants import REGION_DEMAND_WEIGHTS
from common.sim_tools import (
    query_historical_launches,
    get_preorder_signals,
    analyze_social_sentiment,
    get_competitor_intel,
)

forecast_server = FastMCP("Device Forecast Services")

@forecast_server.tool()
def query_historical(device_family: str, lookback_years: int = 3) -> Dict:
    """Return simulated historical launch data (Snowflake-like)."""
    return query_historical_launches(device_family, lookback_years)

@forecast_server.tool()
def preorder_signals(device_name: str) -> Dict:
    """Return simulated manufacturer pre-order signals."""
    return get_preorder_signals(device_name)

@forecast_server.tool()
def social_sentiment(device_name: str) -> Dict:
    """Return simulated social sentiment signals."""
    return analyze_social_sentiment(device_name)

@forecast_server.tool()
def competitor_intel(launch_date: str) -> Dict:
    """Return simulated competitor intelligence around launch window."""
    return get_competitor_intel(launch_date)

@forecast_server.tool()
def generate_demand_forecast(
    device_name: str,
    device_family: str,
    launch_date: str,
    total_supply: int,
    sku_breakdown: Dict[str, int],
    constrain_to_supply: bool = False
) -> Dict:
    """
    Generate demand forecast using the same logic as the LangGraph version:
    - Historical launches baseline + growth
    - Preorder factor
    - Sentiment factor
    - Competitor timing factor
    - Regional breakdown (normalized)
    - Tier breakdown
    - SKU mix from sku_breakdown proportions
    - Weekly curve
    - Confidence score
    """
    historical = query_historical_launches(device_family)
    preorders = get_preorder_signals(device_name)
    sentiment = analyze_social_sentiment(device_name)
    competitor = get_competitor_intel(launch_date)

    if historical["launches"]:
        latest_launch = historical["launches"][-1]
        baseline = latest_launch["total_units_sold"]
        growth_rate = historical["avg_growth_rate"]
    else:
        baseline = total_supply
        growth_rate = 1.0

    preorder_factor = 1.0
    if preorders["total_preorders"] > 250_000:
        preorder_factor = 1.08
    elif preorders["total_preorders"] > 150_000:
        preorder_factor = 1.03

    sentiment_factor = 1.0 + (sentiment["sentiment_score"] - 0.7) * 0.15
    competitor_factor = 1.02 if "favorable" in competitor["window_assessment"] else 0.97

    adjusted_forecast = int(baseline * growth_rate * preorder_factor * sentiment_factor * competitor_factor)
    if constrain_to_supply:
        adjusted_forecast = min(adjusted_forecast, total_supply)

    regional_forecast = {}
    for region, weight in REGION_DEMAND_WEIGHTS.items():
        region_sentiment = sentiment["regional_variations"].get(region, 0.7)
        region_adjustment = 1.0 + (region_sentiment - 0.7) * 0.1
        regional_forecast[region] = int(adjusted_forecast * weight * region_adjustment)

    region_total = sum(regional_forecast.values())
    if region_total > 0:
        scale_factor = adjusted_forecast / region_total
        regional_forecast = {r: int(v * scale_factor) for r, v in regional_forecast.items()}

    tier_weights = {"Flagship": 0.08, "A": 0.28, "B": 0.30, "C": 0.22, "D": 0.12}
    tier_forecast = {tier: int(adjusted_forecast * w) for tier, w in tier_weights.items()}

    total_sku_units = sum(sku_breakdown.values()) if sku_breakdown else 1
    sku_mix = {sku: round(units / total_sku_units, 4) for sku, units in sku_breakdown.items()}

    weekly_curve = [0.45, 0.25, 0.18, 0.12]

    data_quality = 0.85 if len(historical["launches"]) >= 2 else 0.65
    signal_strength = (
        0.3 * (1.0 if preorders["signal_strength"] == "strong" else 0.6) +
        0.2 * sentiment["buzz_volume_normalized"] +
        0.2 * data_quality +
        0.3 * (0.9 if not constrain_to_supply else 0.75)
    )
    confidence = round(min(0.95, max(0.50, signal_strength)), 3)

    return {
        "national_total": adjusted_forecast,
        "confidence_score": confidence,
        "regional_forecast": regional_forecast,
        "tier_forecast": tier_forecast,
        "sku_mix": sku_mix,
        "weekly_curve": weekly_curve,
        "baseline_source": f"Historical {device_family} launches ({len(historical['launches'])} data points)",
        "adjustments_applied": [
            {"factor": "growth_rate", "value": round(growth_rate, 3)},
            {"factor": "preorder_signal", "value": round(preorder_factor, 3)},
            {"factor": "social_sentiment", "value": round(sentiment_factor, 3)},
            {"factor": "competitor_timing", "value": round(competitor_factor, 3)}
        ],
        "key_assumptions": [
            f"Base growth rate of {growth_rate:.1%} from historical launches",
            f"Pre-order conversion rate of {preorders['conversion_rate_estimate']:.1%}",
            f"Social sentiment score of {sentiment['sentiment_score']:.2f} (positive)",
            f"Favorable competitive window with {len(competitor['competing_launches'])} upcoming competitor launches"
        ],
        "risk_factors": [
            {"risk": "Supply chain disruption", "impact": "high", "likelihood": "low"},
            {"risk": "Competitor promotional response", "impact": "medium", "likelihood": "medium"},
            {"risk": "Economic downturn impact", "impact": "medium", "likelihood": "low"}
        ],
        "signals_used": ["historical_data", "preorder_data", "social_sentiment", "competitor_intel"]
    }

if __name__ == "__main__":
    forecast_server.run()
