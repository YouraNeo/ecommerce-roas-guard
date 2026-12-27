# Ecommerce Benchmarks Reference

Use these operating bands as directional context when evaluating outputs from `scripts/audit_ecommerce.py`. Actual targets vary by vertical (consumables vs. high-ticket durable goods vs. apparel).

| Metric | Healthy | Watch | At Risk | Notes |
| --- | --- | --- | --- | --- |
| Blended MER (Net Rev / Ad Spend) | >= 3.5x | 2.0x - 3.49x | < 2.0x | Depends on gross margin; higher margin brands can scale lower MER. |
| ROAS (Gross Rev / Ad Spend) | >= 1.25x Break-Even | 1.0x - 1.24x Break-Even | < Break-Even | Always compare against SKU/channel Break-Even ROAS, not a flat rule of thumb. |
| POAS (Contribution Margin / Ad Spend) | >= 1.50x | 1.00x - 1.49x | < 1.00x | `< 1.00x` means every extra ad dollar loses money before fixed overhead. |
| Contribution Margin % (Pre-Ad) | >= 45% | 30% - 44.9% | < 30% | Apparel/beauty often > 55%; electronics/resale often 20% - 35%. |
| Refund Rate % | <= 5.0% | 5.1% - 10.0% | > 10.0% | Apparel sizing can drift higher, but > 10% erodes POAS sharply. |
| Inventory Days of Cover | 30 - 90 days | 14 - 29 or 91 - 120 days | < 14 or > 120 days | `< 14` risks stockout on winning ads; `> 120` ties up working capital. |

## Interpretation Tips

- **Never optimize on ROAS alone.** A 2.5x ROAS campaign on a 35% contribution margin SKU loses money (`POAS = 0.875x`).
- **Factor in refunds.** High return rates inflate reported platform ROAS while depressing Net Revenue and POAS.
- **Align spend with stock.** Scaling ad spend on a SKU with `< 14` days of cover drives CAC spikes and lost organic rank during stockout.
