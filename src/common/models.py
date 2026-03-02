from __future__ import annotations

from dataclasses import dataclass, asdict
from enum import Enum
from typing import Dict, List, Optional, TypedDict, Any

class LaunchPhase(str, Enum):
    INITIALIZE = "initialize"
    FORECAST = "forecast"
    VALIDATE_FORECAST = "validate_forecast"
    ALLOCATE = "allocate"
    VALIDATE_ALLOCATION = "validate_allocation"
    READINESS = "readiness"
    MARKETING = "marketing"
    REPORT = "report"
    HUMAN_REVIEW = "human_review"
    COMPLETE = "complete"

@dataclass
class RiskFlag:
    level: str          # HIGH, MEDIUM, LOW
    category: str       # forecast, allocation, readiness, workflow
    message: str
    remediation: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)

@dataclass
class StoreProfile:
    store_id: str
    store_name: str
    region: str
    district: str
    tier: str
    square_footage: int
    monthly_traffic: int
    historical_sell_through: float
    capacity: int

    def to_dict(self) -> dict:
        return asdict(self)

class LaunchInput(TypedDict):
    device_name: str
    device_family: str
    launch_date: str  # YYYY-MM-DD
    total_supply: int
    sku_breakdown: Dict[str, int]

class LaunchArtifacts(TypedDict, total=False):
    demand_forecast: Dict[str, Any]
    allocation_plan: Dict[str, Any]
    readiness_assessment: Dict[str, Any]
    marketing_plan: Dict[str, Any]
    final_report: str
    risk_flags: List[Dict[str, Any]]
