# Changelog (YouraLabs)

All notable changes to `ecommerce-roas-guard` are documented in this file.

## [1.0.0] - 2026-12-27

### Added
- Initial YouraLabs-original release of `ecommerce-roas-guard` (MIT License).
- Zero-dependency Python 3.9+ CLI `scripts/audit_ecommerce.py` for offline CSV and JSON ecommerce profit, ad efficiency, and inventory audits.
- Safe metric calculation engine covering Gross/Net Revenue, Refund Rate %, Contribution Margin ($ and %), Post-Ad Profit, Blended MER, ROAS, POAS, Break-Even ROAS, AOV, CAC, and Inventory Days of Cover.
- Ten deterministic audit flags (`ERG-001` through `ERG-010`) with severity scoring (`0-100`) and `--fail-on` CI gate support.
- Four output formats: `text`, `md`, `json`, and self-contained offline light-mode `html` dashboard with pure CSS bar chart.
- Cross-harness `SKILL.md` manifest (`network_access: none`).
- Reference guides: `references/ecommerce-benchmarks.md` and `references/profit-audit-guide.md`.
- Demo fixtures (`assets/sample_ecommerce.csv`, `assets/sample_healthy_ecommerce.json`) and `unittest` suite (`tests/test_audit_ecommerce.py`).
