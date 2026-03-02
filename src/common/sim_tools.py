from __future__ import annotations

import random
from datetime import datetime
from typing import Dict, List

from .constants import REGIONS, TIER_STORE_COUNTS, REGION_DEMAND_WEIGHTS
from .models import StoreProfile

def generate_store_profiles() -> List[StoreProfile]:
    """Generate simulated store profiles for 1,800 stores."""
    stores: List[StoreProfile] = []
    store_counter = 1

    for tier, count in TIER_STORE_COUNTS.items():
        for i in range(count):
            region = REGIONS[store_counter % len(REGIONS)]
            district = f"{region}-D{(store_counter % 5) + 1}"

            sqft = {
                "Flagship": random.randint(8000, 15000),
                "A": random.randint(4000, 8000),
                "B": random.randint(2500, 5000),
                "C": random.randint(1500, 3000),
                "D": random.randint(800, 2000),
            }[tier]

            traffic = int(sqft * random.uniform(2.0, 4.5))
            sell_through = min(0.99, max(0.5, random.gauss(0.78, 0.1)))
            capacity = int(sqft * random.uniform(0.15, 0.25))

            stores.append(StoreProfile(
                store_id=f"S{store_counter:04d}",
                store_name=f"Verizon {region} #{i+1}",
                region=region,
                district=district,
                tier=tier,
                square_footage=sqft,
                monthly_traffic=traffic,
                historical_sell_through=round(sell_through, 3),
                capacity=capacity
            ))
            store_counter += 1

    return stores

def query_historical_launches(device_family: str, lookback_years: int = 3) -> Dict:
    """Simulate querying historical launch data."""
    base_growth = {"iPhone": 1.08, "Galaxy": 1.05, "Pixel": 1.12}.get(device_family, 1.05)

    launches = []
    for year_offset in range(lookback_years, 0, -1):
        growth_factor = base_growth ** (lookback_years - year_offset)
        launches.append({
            "launch_name": f"{device_family} {2024 - year_offset} Launch",
            "year": 2024 - year_offset,
            "total_units_sold": int(2_000_000 * growth_factor * random.uniform(0.9, 1.1)),
            "regional_distribution": {r: round(w + random.uniform(-0.02, 0.02), 3)
                                      for r, w in REGION_DEMAND_WEIGHTS.items()},
            "weekly_curve": [
                round(0.45 + random.uniform(-0.03, 0.03), 3),
                round(0.25 + random.uniform(-0.02, 0.02), 3),
                round(0.18 + random.uniform(-0.02, 0.02), 3),
                round(0.12 + random.uniform(-0.01, 0.01), 3),
            ],
            "sell_through_rate": round(random.uniform(0.72, 0.88), 3)
        })
    return {
        "device_family": device_family,
        "lookback_years": lookback_years,
        "launches": launches,
        "avg_growth_rate": round(base_growth, 3)
    }

def get_preorder_signals(device_name: str) -> Dict:
    """Simulate pre-order data from manufacturer."""
    base_preorders = random.randint(180_000, 350_000)
    return {
        "device": device_name,
        "total_preorders": base_preorders,
        "preorder_by_region": {r: int(base_preorders * w * random.uniform(0.9, 1.1))
                               for r, w in REGION_DEMAND_WEIGHTS.items()},
        "conversion_rate_estimate": round(random.uniform(0.82, 0.95), 3),
        "top_skus": ["256GB Black", "256GB White", "128GB Black"],
        "signal_strength": "strong"
    }

def analyze_social_sentiment(device_name: str) -> Dict:
    """Simulate social media sentiment analysis."""
    return {
        "device": device_name,
        "sentiment_score": round(random.uniform(0.55, 0.92), 3),
        "buzz_volume_normalized": round(random.uniform(0.6, 1.0), 3),
        "key_topics": ["camera upgrade", "battery life", "AI features", "price concern"],
        "regional_variations": {r: round(random.uniform(0.5, 0.95), 3) for r in REGIONS},
        "competitor_comparison_sentiment": round(random.uniform(0.4, 0.8), 3)
    }

def get_competitor_intel(launch_date: str) -> Dict:
    """Simulate competitor intelligence."""
    return {
        "competing_launches": [
            {"device": "Samsung Galaxy S25 Ultra", "launch_date": "2024-10-01", "threat_level": "medium"},
            {"device": "Google Pixel 9 Pro", "launch_date": "2024-10-15", "threat_level": "low"}
        ],
        "promotional_intensity": "high",
        "market_share_trend": "stable",
        "window_assessment": "favorable - 2-week lead before major competitor"
    }

def get_training_status(device_name: str, store_count: int) -> Dict:
    """Simulate LMS training status."""
    statuses = {}
    for i in range(1, store_count + 1):
        total_staff = random.randint(5, 25)
        cert_rate = random.uniform(0.55, 1.0)
        certified = int(total_staff * cert_rate)
        statuses[f"S{i:04d}"] = {
            "total_staff": total_staff,
            "certified_staff": certified,
            "certification_rate": round(certified / total_staff, 3),
            "pending_completions": total_staff - certified
        }
    return statuses

def get_display_status(store_count: int) -> Dict:
    """Simulate merchandising display setup status."""
    statuses = {}
    for i in range(1, store_count + 1):
        statuses[f"S{i:04d}"] = {
            "planogram_received": random.random() > 0.1,
            "display_installed": random.random() > 0.25,
            "demo_units_ready": random.random() > 0.3
        }
    return statuses

def get_staffing_schedule(store_count: int, launch_date: str) -> Dict:
    """Simulate staffing schedule for launch day."""
    statuses = {}
    for i in range(1, store_count + 1):
        expected_traffic = random.randint(50, 500)
        scheduled_hours = random.randint(40, 160)
        coverage = scheduled_hours / (expected_traffic * 0.25)
        statuses[f"S{i:04d}"] = {
            "scheduled_hours": scheduled_hours,
            "expected_traffic": expected_traffic,
            "coverage_ratio": round(min(2.0, coverage), 3),
            "launch_day_adequate": coverage >= 1.0
        }
    return statuses
