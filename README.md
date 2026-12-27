# Ecommerce ROAS Guard (`YouraLabs`)

Offline, zero-dependency ecommerce unit economics, ROAS/POAS profitability, and inventory risk auditor. Built with Python 3.9+ standard library only -- **zero network access**, **zero third-party packages**, and **zero external API calls**.

## What It Checks

- **Unit Economics & Ad Efficiency**: Gross Revenue, Refunds, Net Revenue, Refund Rate %, Variable Costs (COGS, Shipping, Fees), Contribution Margin ($ and %), Post-Ad Profit, Blended MER, ROAS, POAS, Break-Even ROAS, AOV, CAC, and Inventory Days of Cover.
- **10 Deterministic Audit Flags (`ERG-001` to `ERG-010`)**:
  - `ERG-001` (`CRITICAL`): Negative contribution margin SKU
  - `ERG-002` (`CRITICAL`): POAS < 1.0x (losing money on ads)
  - `ERG-003` (`HIGH`): ROAS below break-even
  - `ERG-004` (`HIGH`): Refund rate > 10%
  - `ERG-005` (`MEDIUM`): Duplicate channel/SKU or duplicate row
  - `ERG-006` (`MEDIUM`): Mixed or missing currency
  - `ERG-007` (`HIGH`): Ad spend > 0 with 0 revenue
  - `ERG-008` (`MEDIUM`): Stockout risk (< 14 days of cover)
  - `ERG-009` (`LOW`): Dead stock (> 120 days of cover or zero velocity with stock)
  - `ERG-010` (`INFO`): Missing optional fields (labeled `N/A`)
- **Health Score (`0-100`)**: Deducts `20` per `CRITICAL`, `10` per `HIGH`, `5` per `MEDIUM`, and `2` per `LOW` finding.

## Quick Start

```bash
# Terminal summary (default)
python scripts/audit_ecommerce.py assets/sample_ecommerce.csv

# Markdown report for stakeholders
python scripts/audit_ecommerce.py assets/sample_ecommerce.csv --format md --out report.md

# Machine-readable JSON for agents or CI
python scripts/audit_ecommerce.py assets/sample_healthy_ecommerce.json --format json

# Self-contained offline HTML dashboard
python scripts/audit_ecommerce.py assets/sample_ecommerce.csv --format html --out dashboard.html

# Fail CI on HIGH or CRITICAL findings
python scripts/audit_ecommerce.py assets/sample_ecommerce.csv --fail-on high
```

## Input Format (CSV or JSON)

Supported columns/keys:

| Field | Required | Notes |
| --- | --- | --- |
| `channel` | Recommended | Sales/ad channel name (e.g. `meta`, `google`, `tiktok`, `email`) |
| `sku` | Recommended | Product SKU identifier |
| `currency` | Optional | ISO currency code (e.g. `USD`). JSON may define top-level `currency`. |
| `revenue` | Yes | Gross sales revenue before refunds |
| `refunds` | Optional | Refunded dollar amount (defaults to `0` if omitted, flagged `ERG-010`) |
| `cogs` | Optional | Cost of goods sold |
| `shipping` | Optional | Fulfillment and shipping cost |
| `fees` | Optional | Payment gateway and marketplace fees |
| `ad_spend` | Yes | Paid acquisition spend attributed to the row |
| `orders` | Optional | Number of completed orders |
| `inventory_units` | Optional | On-hand sellable inventory units |
| `daily_velocity` | Optional | Average units sold per day |

## Running Tests

```bash
python -m unittest discover -s tests -v
```

## Repository Layout

- `SKILL.md` -- Cross-harness agent skill manifest
- `scripts/audit_ecommerce.py` -- Zero-dependency CLI calculator and auditor
- `references/ecommerce-benchmarks.md` -- Target bands for MER, ROAS, POAS, margins, refunds, and inventory
- `references/profit-audit-guide.md` -- Exact formulas and step-by-step audit workflow
- `assets/sample_ecommerce.csv` -- Multi-channel demo triggering all audit flags
- `assets/sample_healthy_ecommerce.json` -- Healthy baseline scoring `100/100`
- `tests/test_audit_ecommerce.py` -- Unit test suite

## License

MIT License. Copyright (c) 2026 YouraLabs.
