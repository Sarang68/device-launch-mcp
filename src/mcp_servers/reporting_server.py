from __future__ import annotations

from fastmcp import FastMCP
from typing import Dict, Any, List
from datetime import datetime, timedelta

from common.constants import STORE_TIERS, TIER_STORE_COUNTS

reporting_server = FastMCP("Launch Reporting Services")

@reporting_server.tool()
def generate_launch_report(
    launch_id: str,
    device_name: str,
    launch_date: str,
    total_supply: int,
    demand_forecast: Dict[str, Any],
    allocation_plan: Dict[str, Any],
    readiness_assessment: Dict[str, Any],
    marketing_plan: Dict[str, Any],
    risk_flags: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """Generate an executive-ready report matching your LangGraph reporter_node."""
    forecast = demand_forecast
    allocation = allocation_plan
    readiness = readiness_assessment
    marketing = marketing_plan

    report_lines = []
    report_lines.append("=" * 70)
    report_lines.append(f"  DEVICE LAUNCH PLAN: {device_name.upper()}")
    report_lines.append(f"  Launch ID: {launch_id}")
    report_lines.append(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append("=" * 70)

    # Executive Summary
    report_lines.append("\n━━━ 1. EXECUTIVE SUMMARY ━━━")
    report_lines.append(f"  Device: {device_name}")
    report_lines.append(f"  Launch Date: {launch_date}")
    report_lines.append(f"  Total Supply: {total_supply:,} units")
    report_lines.append(f"  Forecast Demand: {forecast['national_total']:,} units")
    report_lines.append(f"  Forecast Confidence: {forecast['confidence_score']:.1%}")
    report_lines.append(f"  Store Readiness: {readiness['overall_score']:.1%}")
    report_lines.append(f"  Risk Flags: {len(risk_flags)} ({sum(1 for r in risk_flags if r.get('level') == 'HIGH')} HIGH)")

    overall_status = "🟢 GO" if (
        forecast['confidence_score'] >= 0.75 and
        readiness['overall_score'] >= 0.80 and
        not any(r.get('level') == 'HIGH' for r in risk_flags)
    ) else "🟡 CONDITIONAL GO" if forecast['confidence_score'] >= 0.70 else "🔴 REVIEW REQUIRED"
    report_lines.append(f"\n  LAUNCH STATUS: {overall_status}")

    # Demand Forecast
    report_lines.append("\n━━━ 2. DEMAND FORECAST ━━━")
    report_lines.append(f"  National Total: {forecast['national_total']:,} units")
    report_lines.append(f"  Confidence: {forecast['confidence_score']:.1%}")
    report_lines.append("  Regional Breakdown:")
    for region, demand in sorted(forecast['regional_forecast'].items(), key=lambda x: -x[1]):
        pct = (demand / forecast['national_total'] * 100) if forecast['national_total'] else 0.0
        report_lines.append(f"    {region:20s}: {demand:>10,} ({pct:.1f}%)")
    report_lines.append(f"  Weekly Demand Curve: {' → '.join(f'W{i+1}: {w:.0%}' for i, w in enumerate(forecast['weekly_curve']))}")

    # Allocation Plan
    report_lines.append("\n━━━ 3. INVENTORY ALLOCATION ━━━")
    report_lines.append(f"  Total Allocated: {allocation['validation']['total_allocated']:,} units")
    report_lines.append(f"  Stores Covered: {allocation['validation']['total_stores']:,}")
    report_lines.append(f"  Efficiency: {allocation['validation']['efficiency']:.2%}")
    report_lines.append("  By Store Tier:")
    for tier in STORE_TIERS:
        units = allocation['tier_totals'].get(tier, 0)
        report_lines.append(f"    {tier:12s}: {units:>10,} units ({TIER_STORE_COUNTS.get(tier, 0)} stores)")

    # Store Readiness
    report_lines.append("\n━━━ 4. STORE READINESS ━━━")
    report_lines.append(f"  Overall Score: {readiness['overall_score']:.1%}")
    report_lines.append(f"  🟢 GREEN:  {readiness['summary']['GREEN']:,} stores")
    report_lines.append(f"  🟡 YELLOW: {readiness['summary']['YELLOW']:,} stores")
    report_lines.append(f"  🔴 RED:    {readiness['summary']['RED']:,} stores")
    report_lines.append(f"  Remediation Actions: {readiness['remediation_actions_count']:,}")
    report_lines.append(f"    High Priority: {readiness['high_priority_actions']:,}")
    dims = readiness['dimensions']
    report_lines.append(f"  Dimension Averages: Training={dims['avg_training']:.1%}, Display={dims['avg_display']:.1%}, Staffing={dims['avg_staffing']:.1%}")

    # Marketing Plan
    report_lines.append("\n━━━ 5. MARKETING PLAN ━━━")
    report_lines.append(f"  Campaign: {marketing['campaign_name']}")
    report_lines.append(f"  Duration: {marketing['campaign_duration']}")
    report_lines.append("  Promotions:")
    for promo in marketing['key_promotions']:
        report_lines.append(f"    • {promo['name']}: {promo['description']}")
    report_lines.append("  Budget Allocation:")
    for channel, pct in marketing['budget_allocation'].items():
        report_lines.append(f"    {channel:15s}: {pct}")

    # Risk Register
    report_lines.append("\n━━━ 6. RISK REGISTER ━━━")
    if risk_flags:
        for i, rf in enumerate(risk_flags, 1):
            report_lines.append(f"  {i}. [{rf.get('level', 'UNKNOWN')}] {rf.get('category', 'N/A')}: {rf.get('message', '')}")
            if rf.get('remediation'):
                report_lines.append(f"     Remediation: {rf['remediation']}")
    else:
        report_lines.append("  No risk flags raised. ✅")

    # Decisions
    report_lines.append("\n━━━ 7. KEY DECISIONS REQUIRED ━━━")
    decisions = []
    if forecast['confidence_score'] < 0.85:
        decisions.append("Review and approve demand forecast with moderate confidence")
    if readiness['summary']['RED'] > 0:
        decisions.append(f"Approve remediation plan for {readiness['summary']['RED']} RED stores")
    if any(r.get('level') == 'HIGH' for r in risk_flags):
        decisions.append("Address HIGH-level risk flags before launch")
    decisions.append("Final launch approval from VP of Operations")
    for i, d in enumerate(decisions, 1):
        report_lines.append(f"  {i}. {d}")

    # Timeline
    report_lines.append("\n━━━ 8. TIMELINE & MILESTONES ━━━")
    launch = datetime.strptime(launch_date, '%Y-%m-%d')
    milestones = [
        (launch - timedelta(days=14), "Marketing teaser campaign begins"),
        (launch - timedelta(days=10), "Inventory deployment to DCs"),
        (launch - timedelta(days=7), "Store display setup deadline"),
        (launch - timedelta(days=5), "Staff certification deadline"),
        (launch - timedelta(days=3), "Inventory arrives at stores"),
        (launch - timedelta(days=1), "Final readiness check"),
        (launch, f"🚀 LAUNCH DAY: {device_name}"),
        (launch + timedelta(days=7), "Week 1 performance review"),
    ]
    for date, milestone in milestones:
        report_lines.append(f"  {date.strftime('%Y-%m-%d')}  {milestone}")

    report_lines.append("\n" + "=" * 70)
    report_lines.append("  END OF LAUNCH PLAN")
    report_lines.append("=" * 70)

    final_report = "\n".join(report_lines)

    return {
        "final_report": final_report,
        "overall_status": overall_status,
        "decisions_required": decisions,
        "lines": len(report_lines)
    }

if __name__ == "__main__":
    reporting_server.run()
