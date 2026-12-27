---
name: ecommerce-roas-guard
description: >-
  Audit ecommerce unit economics, ROAS, POAS, MER, refunds, contribution margin,
  and inventory cover from CSV or JSON using a zero-dependency local Python
  script. Flags negative-margin SKUs, unprofitable ad spend, high refunds,
  duplicate rows, mixed/missing currencies, zero-revenue spend, stockout risk,
  dead stock, and missing optional fields.
license: MIT
author: YouraLabs
version: 1.0.0
compatibility:
  - claude-code
  - antigravity
  - cursor
  - codex-cli
  - gemini-cli
  - deepseek
network_access: none
---

# Ecommerce ROAS Guard (`YouraLabs`)

Offline, zero-dependency ecommerce profitability, ad efficiency, and inventory risk auditor. Runs strictly locally with Python 3.9+ standard library -- **zero network access**, **zero third-party installs**, and deterministic math.

## When to Activate

- Auditing channel or SKU profitability before scaling paid media spend on Meta, Google, TikTok, or marketplaces.
- Comparing reported platform ROAS against real Break-Even ROAS and POAS (Profit on Ad Spend) after refunds, COGS, shipping, and fees.
- Screening inventory exports for imminent stockouts (`< 14` days of cover) or tied-up dead stock (`> 120` days of cover).
- Reconciling ecommerce CSV/JSON exports for duplicate channel/SKU rows, mixed currencies, or missing optional cost fields.

## Core Workflow

1. **Run the deterministic auditor:**
   ```bash
   python scripts/audit_ecommerce.py <export.csv|export.json> --format md
   ```
   Supported flags:
   - `--format text` (compact terminal summary, default)
   - `--format md` (executive Markdown summary, KPI table, channel table, and flags)
   - `--format json` (strict machine-readable report for agents and CI pipelines)
   - `--format html --out dashboard.html` (self-contained offline light-mode HTML dashboard with pure CSS bar chart)
   - `--out <file>` (write UTF-8 output to disk instead of stdout)
   - `--fail-on critical|high|medium|low|info` (exit code `1` when any flag meets or exceeds threshold)

2. **Interpret the exact metrics:**
   - Read [references/profit-audit-guide.md](references/profit-audit-guide.md) for the exact formulas behind Net Revenue, Contribution Margin, POAS, Break-Even ROAS, Blended MER, AOV, CAC, and Days of Cover.
   - Read [references/ecommerce-benchmarks.md](references/ecommerce-benchmarks.md) for healthy vs. at-risk operating targets.

3. **Prioritize remediations by severity:**
   - `CRITICAL` (`-20` pts): `ERG-001` negative contribution margin SKU; `ERG-002` POAS `< 1.0x` (losing money on ads).
   - `HIGH` (`-10` pts): `ERG-003` ROAS below break-even; `ERG-004` refund rate `> 10%`; `ERG-007` ad spend `> 0` with zero revenue.
   - `MEDIUM` (`-5` pts): `ERG-005` duplicate channel/SKU row; `ERG-006` mixed or missing currency; `ERG-008` stockout risk (`< 14` days of cover).
   - `LOW` (`-2` pts): `ERG-009` dead stock (`> 120` days of cover or zero velocity with on-hand units).
   - `INFO` (`0` pts): `ERG-010` missing optional fields (labeled `N/A`).

## Input Schema

Accepts CSV or JSON (either a top-level array of row objects, or an object with a `rows` array and optional `currency`):

`channel, sku, currency, revenue, refunds, cogs, shipping, fees, ad_spend, orders, inventory_units, daily_velocity`

Do not invent missing values. Leave absent optional fields blank so the script labels them `N/A` and emits `ERG-010`.

## Guardrails

- **Offline only**: Never fetch external ad-platform APIs or send exports over the network.
- **No fabricated numbers**: Quote exact outputs from `scripts/audit_ecommerce.py`.
- **Safe arithmetic**: Zero denominators always resolve to `N/A` (`null` in JSON) with no exceptions.
- **Self-test**: Run `python -m unittest discover -s tests -v` after any modification.
