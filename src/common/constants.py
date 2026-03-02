REGIONS = [
    "Northeast", "Southeast", "Midwest", "Southwest",
    "West", "Mid-Atlantic", "Mountain", "Pacific Northwest", "South Central"
]

STORE_TIERS = ["Flagship", "A", "B", "C", "D"]

TIER_MULTIPLIERS = {
    "Flagship": 1.20,
    "A": 1.10,
    "B": 1.00,
    "C": 0.90,
    "D": 0.80
}

TIER_STORE_COUNTS = {
    "Flagship": 25,
    "A": 200,
    "B": 500,
    "C": 600,
    "D": 475
}

REGION_DEMAND_WEIGHTS = {
    "Northeast": 0.14,
    "Southeast": 0.16,
    "Midwest": 0.12,
    "Southwest": 0.10,
    "West": 0.15,
    "Mid-Atlantic": 0.11,
    "Mountain": 0.06,
    "Pacific Northwest": 0.08,
    "South Central": 0.08
}
