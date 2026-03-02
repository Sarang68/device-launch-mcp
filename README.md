# Device Launch Planning (MCP Multi-Agent)

This repo recreates the original LangGraph-based *Device Launch Planning Agent System* using the **MCP (Model Context Protocol)** framework.

Instead of LangGraph nodes + conditional edges, we implement **five MCP domain servers** (each exposing tools) and a **Coordinator** that orchestrates the workflow by calling those tools—mirroring the MCP + A2A lab patterns (FastMCP servers + Client tool calls).

## What You Get

**Five MCP servers (domain specialists):**
1. **Forecast Server** (`Device Forecast Services`)
2. **Allocation Server** (`Inventory Allocation Services`)
3. **Readiness Server** (`Store Readiness Services`)
4. **Marketing Server** (`Marketing Coordination Services`)
5. **Reporting Server** (`Launch Reporting Services`)

**Coordinator:**
- `src/coordinator/launch_manager.py` runs the end-to-end planning workflow.
- Implements the same quality gates and loops as the LangGraph version:
  - Re-forecast if demand exceeds supply by >15%
  - Retry allocation if validation fails
  - Raise risk flags for low confidence and low readiness

---

## Architecture

### MCP-first Hub-and-Spoke

- Domain servers expose tools (functions).
- Coordinator acts as the “Launch Program Manager” and calls tools via MCP `Client`.

```
Coordinator
  ├─ Forecast tools → demand_forecast
  ├─ Allocation tools → allocation_plan (+ validation loop)
  ├─ Readiness tools → readiness_assessment (+ risk flags)
  ├─ Marketing tools → marketing_plan
  └─ Reporting tools → final_report
```

---

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## Run (Recommended: In-Memory MCP Clients)

This implementation uses **in-memory** MCP clients (same process) for simplicity and reproducibility.

```bash
PYTHONPATH=src python -m coordinator.launch_manager
```

You should see a full executive report printed.

---

## Key Logic Parity With LangGraph Version

### Store Tier Multipliers (Allocation)

- Flagship 120%
- A 110%
- B 100%
- C 90%
- D 80%

Allocation algorithm:
1. Allocate region totals from forecast
2. Distribute inside each region by store score = traffic * sell_through
3. Apply tier multipliers
4. Enforce min units/store and max store capacity
5. Normalize to match total supply
6. Fix rounding remainder to highest-priority stores

### Readiness Scoring

Dimensions:
- TRAINING (certification rate)
- DISPLAY (planogram + install + demo readiness)
- STAFFING (coverage ratio)

Weighted overall:
- training 35%
- display 35%
- staffing 30%

Status:
- GREEN >= 0.85
- YELLOW >= 0.60
- RED < 0.60

Overall readiness score:
- % of GREEN stores

### Risk Flags

Coordinator raises structured risk flags:
- MEDIUM: low confidence forecast, forecast overshoot, allocation warnings
- HIGH: readiness below 80%, allocation repeatedly failing, max iterations reached

---

## Code Map

- `src/common/`
  - `constants.py`: regions, tier multipliers, demand weights
  - `models.py`: dataclasses + typed schemas
  - `sim_tools.py`: simulated enterprise “tools” (Snowflake/LMS/etc)

- `src/mcp_servers/`
  - `forecast_server.py`
  - `allocation_server.py`
  - `readiness_server.py`
  - `marketing_server.py`
  - `reporting_server.py`

- `src/coordinator/`
  - `launch_manager.py`: orchestrates end-to-end flow

---

## Extending This Repo

### Replace simulated tools with real enterprise integrations

Swap functions in `src/common/sim_tools.py` with:
- Snowflake/warehouse queries
- OEM preorder feeds
- social listening APIs
- LMS, merchandising, workforce tools

### Add new “agents”

Add a new MCP server (or expand an existing one) with tools:
- Pricing optimization
- Supply chain risk modeling
- Returns/refurb flows
- Post-launch KPI monitoring

Then call it from the coordinator.

---

## License

Choose a license (MIT/Apache-2.0/etc) and add it here.
