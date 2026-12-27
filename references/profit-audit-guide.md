# Profit & ROAS Audit Guide

Exact formulas implemented in `scripts/audit_ecommerce.py` and the recommended triage sequence.

## Core Formulas

For each row (and aggregated across the portfolio and per channel):

- `net_revenue = revenue - refunds`
- `refund_rate_pct = (refunds / revenue) * 100` (if `revenue > 0`, else `N/A`)
- `variable_costs = cogs + shipping + fees`
- `contribution_margin = net_revenue - variable_costs` (pre-ad contribution dollars)
- `contribution_margin_pct = (contribution_margin / net_revenue) * 100` (if `net_revenue > 0`, else `N/A`)
- `post_ad_profit = contribution_margin - ad_spend`
- `blended_mer = net_revenue / ad_spend` (if `ad_spend > 0`, else `N/A`)
- `roas = revenue / ad_spend` (if `ad_spend > 0`, else `N/A`)
- `poas = contribution_margin / ad_spend` (if `ad_spend > 0`, else `N/A`)
- `break_even_roas = revenue / contribution_margin` (if `contribution_margin > 0`, else `N/A`)
  - Algebraically, `roas >= break_even_roas` is equivalent to `poas >= 1.0x` even when refunds are non-zero.
- `aov = net_revenue / orders` (if `orders > 0`, else `N/A`)
- `cac = ad_spend / orders` (if `orders > 0`, else `N/A`)
- `days_of_cover = inventory_units / daily_velocity` (if `daily_velocity > 0`, else `N/A`)

## Audit Flag Rules (`ERG-001` to `ERG-010`)

| Code | Severity | Penalty | Trigger Condition |
| --- | --- | --- | --- |
| `ERG-001` | `CRITICAL` | -20 | SKU/row has `contribution_margin < 0` |
| `ERG-002` | `CRITICAL` | -20 | Portfolio or row has `ad_spend > 0` and `poas < 1.0` |
| `ERG-003` | `HIGH` | -10 | Portfolio or row has `ad_spend > 0` and `roas < break_even_roas` (or non-positive CM) |
| `ERG-004` | `HIGH` | -10 | Portfolio or row has `refund_rate_pct > 10.0` |
| `ERG-005` | `MEDIUM` | -5 | Duplicate `(channel, sku)` key or exact duplicate row detected |
| `ERG-006` | `MEDIUM` | -5 | Multiple distinct currencies or missing currency value(s) |
| `ERG-007` | `HIGH` | -10 | Row has `ad_spend > 0` and `revenue <= 0` |
| `ERG-008` | `MEDIUM` | -5 | Row has `daily_velocity > 0` and `days_of_cover < 14` |
| `ERG-009` | `LOW` | -2 | Row has `daily_velocity > 0` and `days_of_cover > 120`, or `inventory_units > 0` with `daily_velocity == 0` |
| `ERG-010` | `INFO` | 0 | One or more optional fields are missing/blank (reported as `N/A`) |

Health score starts at `100`, subtracts the penalty for each triggered flag instance, and clamps to `[0, 100]`.

## Triage Workflow

1. **Fix data integrity first** (`ERG-005`, `ERG-006`, `ERG-010`): Deduplicate exports, normalize currency, and backfill missing COGS/shipping/fees before acting on ROAS.
2. **Stop bleeding cash** (`ERG-001`, `ERG-007`, `ERG-002`): Pause zero-revenue ad sets and negative-margin SKUs immediately.
3. **Fix unit economics** (`ERG-003`, `ERG-004`): Raise AOV/bundles, tighten targeting, or fix sizing/product defects driving > 10% refunds.
4. **Balance inventory** (`ERG-008`, `ERG-009`): Throttle spend or expedite POs for `< 14` day cover SKUs; discount or bundle `> 120` day dead stock.
