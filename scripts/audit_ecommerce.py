#!/usr/bin/env python3
"""
audit_ecommerce.py - Offline ecommerce profitability, ROAS/POAS, and inventory auditor.

Copyright (c) 2026 YouraLabs (MIT License).
Python 3.9+ standard library only. Zero network calls.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SEVERITY_ORDER = {
    "CRITICAL": 4,
    "HIGH": 3,
    "MEDIUM": 2,
    "LOW": 1,
    "INFO": 0,
}

SEVERITY_PENALTY = {
    "CRITICAL": 20,
    "HIGH": 10,
    "MEDIUM": 5,
    "LOW": 2,
    "INFO": 0,
}

OPTIONAL_NUMERIC_FIELDS = (
    "refunds",
    "cogs",
    "shipping",
    "fees",
    "orders",
    "inventory_units",
    "daily_velocity",
)

ALL_NUMERIC_FIELDS = ("revenue", "ad_spend") + OPTIONAL_NUMERIC_FIELDS


def safe_div(numerator: float, denominator: Optional[float]) -> Optional[float]:
    if denominator is None or denominator == 0:
        return None
    return numerator / denominator


def safe_pct(numerator: float, denominator: Optional[float]) -> Optional[float]:
    ratio = safe_div(numerator, denominator)
    return None if ratio is None else ratio * 100.0


def fmt_num(value: Optional[float], decimals: int = 2, prefix: str = "", suffix: str = "") -> str:
    if value is None:
        return "N/A"
    return f"{prefix}{value:,.{decimals}f}{suffix}"


def fmt_money(value: Optional[float], currency: str = "") -> str:
    if value is None:
        return "N/A"
    label = f" {currency}" if currency else ""
    sign = "-" if value < 0 else ""
    return f"{sign}{abs(value):,.2f}{label}"


def parse_optional_float(raw: Any) -> Tuple[Optional[float], bool]:
    """Return (parsed_value, is_missing)."""
    if raw is None:
        return None, True
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        return float(raw), False
    text = str(raw).strip()
    if text == "" or text.upper() == "N/A" or text.lower() == "null":
        return None, True
    cleaned = text.replace(",", "").replace("$", "")
    return float(cleaned), False


def load_rows(input_path: Path) -> Tuple[List[Dict[str, Any]], str]:
    suffix = input_path.suffix.lower()
    raw_text = input_path.read_text(encoding="utf-8")
    default_currency = ""

    if suffix == ".json":
        payload = json.loads(raw_text)
        if isinstance(payload, dict):
            default_currency = str(payload.get("currency") or "").strip().upper()
            raw_rows = payload.get("rows")
            if raw_rows is None:
                raw_rows = payload.get("items") or payload.get("records")
            if not isinstance(raw_rows, list):
                raise ValueError("JSON object must contain a list under 'rows', 'items', or 'records'.")
        elif isinstance(payload, list):
            raw_rows = payload
        else:
            raise ValueError("JSON input must be a list of row objects or an object containing 'rows'.")
    elif suffix == ".csv":
        reader = csv.DictReader(raw_text.splitlines())
        raw_rows = list(reader)
    else:
        raise ValueError(f"Unsupported file extension '{suffix}'. Use .csv or .json.")

    normalized: List[Dict[str, Any]] = []
    for idx, raw in enumerate(raw_rows, start=1):
        if not isinstance(raw, dict):
            raise ValueError(f"Row {idx} must be an object/mapping.")
        row: Dict[str, Any] = {
            "row_index": idx,
            "channel": str(raw.get("channel") or "unknown").strip() or "unknown",
            "sku": str(raw.get("sku") or f"ROW-{idx}").strip() or f"ROW-{idx}",
            "currency": str(raw.get("currency") or default_currency).strip().upper(),
            "missing_fields": [],
        }
        if not row["currency"]:
            row["missing_fields"].append("currency")

        for field in ALL_NUMERIC_FIELDS:
            val, is_missing = parse_optional_float(raw.get(field))
            if is_missing:
                row["missing_fields"].append(field)
                row[field] = None
            else:
                row[field] = val
        normalized.append(row)

    return normalized, default_currency


def compute_metrics(
    revenue: float,
    refunds: float,
    cogs: float,
    shipping: float,
    fees: float,
    ad_spend: float,
    orders: Optional[float],
    inventory_units: Optional[float] = None,
    daily_velocity: Optional[float] = None,
) -> Dict[str, Optional[float]]:
    net_revenue = revenue - refunds
    variable_costs = cogs + shipping + fees
    contribution_margin = net_revenue - variable_costs
    post_ad_profit = contribution_margin - ad_spend

    refund_rate_pct = safe_pct(refunds, revenue)
    cm_pct = safe_pct(contribution_margin, net_revenue)
    blended_mer = safe_div(net_revenue, ad_spend)
    roas = safe_div(revenue, ad_spend)
    poas = safe_div(contribution_margin, ad_spend)
    break_even_roas = safe_div(revenue, contribution_margin) if contribution_margin > 0 else None
    aov = safe_div(net_revenue, orders) if orders is not None else None
    cac = safe_div(ad_spend, orders) if orders is not None else None
    days_of_cover = (
        safe_div(inventory_units, daily_velocity)
        if (inventory_units is not None and daily_velocity is not None)
        else None
    )

    return {
        "gross_revenue": round(revenue, 2),
        "refunds": round(refunds, 2),
        "net_revenue": round(net_revenue, 2),
        "refund_rate_pct": None if refund_rate_pct is None else round(refund_rate_pct, 2),
        "cogs": round(cogs, 2),
        "shipping": round(shipping, 2),
        "fees": round(fees, 2),
        "variable_costs": round(variable_costs, 2),
        "contribution_margin": round(contribution_margin, 2),
        "contribution_margin_pct": None if cm_pct is None else round(cm_pct, 2),
        "ad_spend": round(ad_spend, 2),
        "post_ad_profit": round(post_ad_profit, 2),
        "blended_mer": None if blended_mer is None else round(blended_mer, 2),
        "roas": None if roas is None else round(roas, 2),
        "poas": None if poas is None else round(poas, 2),
        "break_even_roas": None if break_even_roas is None else round(break_even_roas, 2),
        "orders": None if orders is None else round(orders, 2),
        "aov": None if aov is None else round(aov, 2),
        "cac": None if cac is None else round(cac, 2),
        "inventory_units": None if inventory_units is None else round(inventory_units, 2),
        "daily_velocity": None if daily_velocity is None else round(daily_velocity, 2),
        "days_of_cover": None if days_of_cover is None else round(days_of_cover, 2),
    }


def make_flag(code: str, severity: str, scope: str, message: str, value: str = "N/A") -> Dict[str, str]:
    return {
        "code": code,
        "severity": severity,
        "scope": scope,
        "message": message,
        "value": value,
    }


def audit_data(rows: List[Dict[str, Any]], source_name: str = "") -> Dict[str, Any]:
    flags: List[Dict[str, str]] = []
    row_results: List[Dict[str, Any]] = []
    channel_buckets: Dict[str, Dict[str, float]] = defaultdict(
        lambda: {
            "revenue": 0.0,
            "refunds": 0.0,
            "cogs": 0.0,
            "shipping": 0.0,
            "fees": 0.0,
            "ad_spend": 0.0,
            "orders": 0.0,
            "has_orders": 0.0,
        }
    )

    totals = {
        "revenue": 0.0,
        "refunds": 0.0,
        "cogs": 0.0,
        "shipping": 0.0,
        "fees": 0.0,
        "ad_spend": 0.0,
        "orders": 0.0,
    }
    any_orders_present = False
    currencies_seen = set()
    missing_currency_rows: List[int] = []
    seen_keys: Dict[Tuple[str, str], int] = {}
    missing_field_map: Dict[str, List[int]] = defaultdict(list)

    for row in rows:
        idx = row["row_index"]
        channel = row["channel"]
        sku = row["sku"]
        scope = f"{channel}/{sku} (row {idx})"

        if row["currency"]:
            currencies_seen.add(row["currency"])
        else:
            missing_currency_rows.append(idx)

        for field in row["missing_fields"]:
            if field != "currency":
                missing_field_map[field].append(idx)

        key = (channel.lower(), sku.lower())
        if key in seen_keys:
            flags.append(
                make_flag(
                    "ERG-005",
                    "MEDIUM",
                    scope,
                    f"Duplicate channel/SKU row (matches row {seen_keys[key]}).",
                    f"{channel}/{sku}",
                )
            )
        else:
            seen_keys[key] = idx

        revenue = row["revenue"] if row["revenue"] is not None else 0.0
        ad_spend = row["ad_spend"] if row["ad_spend"] is not None else 0.0
        refunds = row["refunds"] if row["refunds"] is not None else 0.0
        cogs = row["cogs"] if row["cogs"] is not None else 0.0
        shipping = row["shipping"] if row["shipping"] is not None else 0.0
        fees = row["fees"] if row["fees"] is not None else 0.0
        orders = row["orders"]
        inventory_units = row["inventory_units"]
        daily_velocity = row["daily_velocity"]

        metrics = compute_metrics(
            revenue=revenue,
            refunds=refunds,
            cogs=cogs,
            shipping=shipping,
            fees=fees,
            ad_spend=ad_spend,
            orders=orders,
            inventory_units=inventory_units,
            daily_velocity=daily_velocity,
        )

        # Totals & channel rollups
        totals["revenue"] += revenue
        totals["refunds"] += refunds
        totals["cogs"] += cogs
        totals["shipping"] += shipping
        totals["fees"] += fees
        totals["ad_spend"] += ad_spend
        if orders is not None:
            totals["orders"] += orders
            any_orders_present = True

        bucket = channel_buckets[channel]
        bucket["revenue"] += revenue
        bucket["refunds"] += refunds
        bucket["cogs"] += cogs
        bucket["shipping"] += shipping
        bucket["fees"] += fees
        bucket["ad_spend"] += ad_spend
        if orders is not None:
            bucket["orders"] += orders
            bucket["has_orders"] = 1.0

        # Row-level flags
        cm = metrics["contribution_margin"] or 0.0
        poas = metrics["poas"]
        roas = metrics["roas"]
        be_roas = metrics["break_even_roas"]
        refund_rate = metrics["refund_rate_pct"]
        days_cover = metrics["days_of_cover"]

        if cm < 0:
            flags.append(
                make_flag(
                    "ERG-001",
                    "CRITICAL",
                    scope,
                    "Negative contribution margin SKU.",
                    fmt_money(cm, row["currency"]),
                )
            )

        if ad_spend > 0 and revenue <= 0:
            flags.append(
                make_flag(
                    "ERG-007",
                    "HIGH",
                    scope,
                    "Ad spend > 0 with zero revenue.",
                    fmt_money(ad_spend, row["currency"]),
                )
            )

        if ad_spend > 0 and poas is not None and poas < 1.0:
            flags.append(
                make_flag(
                    "ERG-002",
                    "CRITICAL",
                    scope,
                    "POAS < 1.0x (losing money on ads).",
                    fmt_num(poas, 2, suffix="x"),
                )
            )

        if ad_spend > 0 and roas is not None:
            if be_roas is None and cm <= 0:
                flags.append(
                    make_flag(
                        "ERG-003",
                        "HIGH",
                        scope,
                        "ROAS cannot break even because contribution margin is non-positive.",
                        fmt_num(roas, 2, suffix="x"),
                    )
                )
            elif be_roas is not None and roas < be_roas:
                flags.append(
                    make_flag(
                        "ERG-003",
                        "HIGH",
                        scope,
                        f"ROAS below break-even ({fmt_num(be_roas, 2, suffix='x')}).",
                        fmt_num(roas, 2, suffix="x"),
                    )
                )

        if refund_rate is not None and refund_rate > 10.0:
            flags.append(
                make_flag(
                    "ERG-004",
                    "HIGH",
                    scope,
                    "Refund rate exceeds 10%.",
                    fmt_num(refund_rate, 2, suffix="%"),
                )
            )

        if days_cover is not None and days_cover < 14.0:
            flags.append(
                make_flag(
                    "ERG-008",
                    "MEDIUM",
                    scope,
                    "Stockout risk (< 14 days of cover).",
                    fmt_num(days_cover, 1, suffix="d"),
                )
            )
        elif days_cover is not None and days_cover > 120.0:
            flags.append(
                make_flag(
                    "ERG-009",
                    "LOW",
                    scope,
                    "Dead stock risk (> 120 days of cover).",
                    fmt_num(days_cover, 1, suffix="d"),
                )
            )
        elif (
            inventory_units is not None
            and inventory_units > 0
            and daily_velocity is not None
            and daily_velocity == 0
        ):
            flags.append(
                make_flag(
                    "ERG-009",
                    "LOW",
                    scope,
                    "Dead stock risk (inventory on hand with zero daily velocity).",
                    f"{int(inventory_units)} units",
                )
            )

        row_results.append(
            {
                "row_index": idx,
                "channel": channel,
                "sku": sku,
                "currency": row["currency"] or "N/A",
                "missing_fields": list(row["missing_fields"]),
                "metrics": metrics,
            }
        )

    # Currency checks (ERG-006)
    if len(currencies_seen) > 1:
        flags.append(
            make_flag(
                "ERG-006",
                "MEDIUM",
                "portfolio",
                f"Mixed currencies detected: {', '.join(sorted(currencies_seen))}.",
                str(len(currencies_seen)),
            )
        )
    if missing_currency_rows:
        flags.append(
            make_flag(
                "ERG-006",
                "MEDIUM",
                "portfolio",
                f"Missing currency on row(s): {', '.join(str(r) for r in missing_currency_rows)}.",
                "N/A",
            )
        )

    # Missing optional fields (ERG-010)
    if missing_field_map:
        details = "; ".join(
            f"{field} (rows {','.join(str(r) for r in row_ids)})"
            for field, row_ids in sorted(missing_field_map.items())
        )
        flags.append(
            make_flag(
                "ERG-010",
                "INFO",
                "portfolio",
                f"Missing optional fields labeled N/A: {details}.",
                str(len(missing_field_map)),
            )
        )

    display_currency = next(iter(currencies_seen)) if len(currencies_seen) == 1 else ""
    summary = compute_metrics(
        revenue=totals["revenue"],
        refunds=totals["refunds"],
        cogs=totals["cogs"],
        shipping=totals["shipping"],
        fees=totals["fees"],
        ad_spend=totals["ad_spend"],
        orders=totals["orders"] if any_orders_present else None,
    )

    channels: List[Dict[str, Any]] = []
    for channel_name in sorted(channel_buckets.keys()):
        b = channel_buckets[channel_name]
        c_metrics = compute_metrics(
            revenue=b["revenue"],
            refunds=b["refunds"],
            cogs=b["cogs"],
            shipping=b["shipping"],
            fees=b["fees"],
            ad_spend=b["ad_spend"],
            orders=b["orders"] if b["has_orders"] > 0 else None,
        )
        channels.append({"channel": channel_name, "metrics": c_metrics})

    # Sort flags deterministically by severity then code
    flags.sort(key=lambda f: (-SEVERITY_ORDER[f["severity"]], f["code"], f["scope"]))

    penalty = sum(SEVERITY_PENALTY[f["severity"]] for f in flags)
    score = max(0, 100 - penalty)

    counts = {sev: 0 for sev in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO")}
    for f in flags:
        counts[f["severity"]] += 1

    return {
        "source": source_name,
        "currency": display_currency or ("MIXED" if len(currencies_seen) > 1 else "N/A"),
        "row_count": len(rows),
        "health_score": score,
        "flag_counts": counts,
        "summary": summary,
        "channels": channels,
        "rows": row_results,
        "flags": flags,
    }


def render_text(report: Dict[str, Any]) -> str:
    s = report["summary"]
    ccy = "" if report["currency"] in ("N/A", "MIXED") else report["currency"]
    lines = [
        "=== Ecommerce ROAS Guard Report ===",
        f"Source       : {report['source'] or 'in-memory'}",
        f"Rows         : {report['row_count']}",
        f"Currency     : {report['currency']}",
        f"Health Score : {report['health_score']}/100",
        "",
        "--- Portfolio Summary ---",
        f"Gross Revenue       : {fmt_money(s['gross_revenue'], ccy)}",
        f"Refunds             : {fmt_money(s['refunds'], ccy)} ({fmt_num(s['refund_rate_pct'], 2, suffix='%')})",
        f"Net Revenue         : {fmt_money(s['net_revenue'], ccy)}",
        f"Contribution Margin : {fmt_money(s['contribution_margin'], ccy)} ({fmt_num(s['contribution_margin_pct'], 2, suffix='%')})",
        f"Ad Spend            : {fmt_money(s['ad_spend'], ccy)}",
        f"Post-Ad Profit      : {fmt_money(s['post_ad_profit'], ccy)}",
        f"Blended MER         : {fmt_num(s['blended_mer'], 2, suffix='x')}",
        f"ROAS (Gross)        : {fmt_num(s['roas'], 2, suffix='x')}",
        f"Break-Even ROAS     : {fmt_num(s['break_even_roas'], 2, suffix='x')}",
        f"POAS                : {fmt_num(s['poas'], 2, suffix='x')}",
        f"AOV (Net)           : {fmt_money(s['aov'], ccy)}",
        f"CAC                 : {fmt_money(s['cac'], ccy)}",
        "",
        "--- Channels ---",
    ]
    for ch in report["channels"]:
        m = ch["metrics"]
        lines.append(
            f"- {ch['channel']}: NetRev={fmt_money(m['net_revenue'], ccy)} | "
            f"AdSpend={fmt_money(m['ad_spend'], ccy)} | "
            f"ROAS={fmt_num(m['roas'], 2, suffix='x')} | "
            f"POAS={fmt_num(m['poas'], 2, suffix='x')} | "
            f"CM%={fmt_num(m['contribution_margin_pct'], 1, suffix='%')}"
        )

    lines.append("")
    counts = report["flag_counts"]
    lines.append(
        "--- Flags "
        f"(CRITICAL={counts['CRITICAL']} HIGH={counts['HIGH']} "
        f"MEDIUM={counts['MEDIUM']} LOW={counts['LOW']} INFO={counts['INFO']}) ---"
    )
    if not report["flags"]:
        lines.append("PASS - Zero issues detected.")
    else:
        for f in report["flags"]:
            lines.append(f"[{f['severity']}] {f['code']} | {f['scope']} | {f['value']} | {f['message']}")
    return "\n".join(lines)


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    ccy = "" if report["currency"] in ("N/A", "MIXED") else report["currency"]
    counts = report["flag_counts"]
    lines = [
        "# Ecommerce ROAS Guard Report",
        "",
        f"- **Source:** `{report['source'] or 'in-memory'}`",
        f"- **Rows:** `{report['row_count']}`",
        f"- **Currency:** `{report['currency']}`",
        f"- **Health Score:** **{report['health_score']}/100**",
        f"- **Flags:** CRITICAL `{counts['CRITICAL']}` | HIGH `{counts['HIGH']}` | MEDIUM `{counts['MEDIUM']}` | LOW `{counts['LOW']}` | INFO `{counts['INFO']}`",
        "",
        "## Portfolio KPIs",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Gross Revenue | {fmt_money(s['gross_revenue'], ccy)} |",
        f"| Refunds | {fmt_money(s['refunds'], ccy)} |",
        f"| Refund Rate | {fmt_num(s['refund_rate_pct'], 2, suffix='%')} |",
        f"| Net Revenue | {fmt_money(s['net_revenue'], ccy)} |",
        f"| Variable Costs (COGS + Ship + Fees) | {fmt_money(s['variable_costs'], ccy)} |",
        f"| Contribution Margin (Pre-Ad) | {fmt_money(s['contribution_margin'], ccy)} |",
        f"| Contribution Margin % | {fmt_num(s['contribution_margin_pct'], 2, suffix='%')} |",
        f"| Ad Spend | {fmt_money(s['ad_spend'], ccy)} |",
        f"| Post-Ad Profit | {fmt_money(s['post_ad_profit'], ccy)} |",
        f"| Blended MER | {fmt_num(s['blended_mer'], 2, suffix='x')} |",
        f"| ROAS (Gross) | {fmt_num(s['roas'], 2, suffix='x')} |",
        f"| Break-Even ROAS | {fmt_num(s['break_even_roas'], 2, suffix='x')} |",
        f"| POAS | {fmt_num(s['poas'], 2, suffix='x')} |",
        f"| AOV (Net) | {fmt_money(s['aov'], ccy)} |",
        f"| CAC | {fmt_money(s['cac'], ccy)} |",
        "",
        "## Channel Breakdown",
        "",
        "| Channel | Net Revenue | Ad Spend | CM % | ROAS | POAS | MER |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for ch in report["channels"]:
        m = ch["metrics"]
        lines.append(
            f"| {ch['channel']} | {fmt_money(m['net_revenue'], ccy)} | {fmt_money(m['ad_spend'], ccy)} | "
            f"{fmt_num(m['contribution_margin_pct'], 2, suffix='%')} | {fmt_num(m['roas'], 2, suffix='x')} | "
            f"{fmt_num(m['poas'], 2, suffix='x')} | {fmt_num(m['blended_mer'], 2, suffix='x')} |"
        )

    lines.extend(["", "## Audit Flags", ""])
    if not report["flags"]:
        lines.append("PASS: No audit flags triggered.")
    else:
        lines.extend([
            "| Severity | Code | Scope | Value | Message |",
            "| --- | --- | --- | --- | --- |",
        ])
        for f in report["flags"]:
            lines.append(
                f"| {f['severity']} | `{f['code']}` | {f['scope']} | {f['value']} | {f['message']} |"
            )
    return "\n".join(lines)


def render_html(report: Dict[str, Any]) -> str:
    s = report["summary"]
    ccy = "" if report["currency"] in ("N/A", "MIXED") else report["currency"]
    score = report["health_score"]
    score_color = "#15803d" if score >= 80 else ("#b45309" if score >= 50 else "#b91c1c")

    max_rev = max([abs(c["metrics"]["net_revenue"] or 0.0) for c in report["channels"]] + [1.0])
    chart_rows = []
    for ch in report["channels"]:
        m = ch["metrics"]
        net_rev = m["net_revenue"] or 0.0
        ad_spend = m["ad_spend"] or 0.0
        rev_w = max(0.0, min(100.0, (abs(net_rev) / max_rev) * 100.0))
        spend_w = max(0.0, min(100.0, (abs(ad_spend) / max_rev) * 100.0))
        poas_val = m["poas"]
        poas_badge = "#15803d" if (poas_val is not None and poas_val >= 1.5) else (
            "#b45309" if (poas_val is not None and poas_val >= 1.0) else "#b91c1c"
        )
        chart_rows.append(
            f"""
            <div class="bar-group">
              <div class="bar-label">
                <span>{html.escape(ch['channel'])}</span>
                <span style="color:{poas_badge};font-weight:600;">POAS {html.escape(fmt_num(poas_val, 2, suffix='x'))}</span>
              </div>
              <div class="bar-track"><div class="bar-fill rev" style="width:{rev_w:.1f}%;"></div></div>
              <div class="bar-sub">Net Rev: {html.escape(fmt_money(net_rev, ccy))}</div>
              <div class="bar-track"><div class="bar-fill spend" style="width:{spend_w:.1f}%;"></div></div>
              <div class="bar-sub">Ad Spend: {html.escape(fmt_money(ad_spend, ccy))} | ROAS: {html.escape(fmt_num(m['roas'], 2, suffix='x'))}</div>
            </div>"""
        )

    flag_rows_html = []
    if not report["flags"]:
        flag_rows_html.append('<tr><td colspan="5" class="pass-cell">PASS: Zero issues detected.</td></tr>')
    else:
        for f in report["flags"]:
            sev = f["severity"].lower()
            flag_rows_html.append(
                f"<tr>"
                f'<td><span class="badge {sev}">{html.escape(f["severity"])}</span></td>'
                f'<td><code>{html.escape(f["code"])}</code></td>'
                f"<td>{html.escape(f['scope'])}</td>"
                f"<td>{html.escape(f['value'])}</td>"
                f"<td>{html.escape(f['message'])}</td>"
                f"</tr>"
            )

    kpis = [
        ("Health Score", f"{score}/100", score_color),
        ("Net Revenue", fmt_money(s["net_revenue"], ccy), "#0f172a"),
        ("Contribution Margin", f"{fmt_num(s['contribution_margin_pct'], 2, suffix='%')}", "#0f172a"),
        ("Blended MER", fmt_num(s["blended_mer"], 2, suffix="x"), "#0f172a"),
        ("ROAS (Gross)", fmt_num(s["roas"], 2, suffix="x"), "#0f172a"),
        ("Break-Even ROAS", fmt_num(s["break_even_roas"], 2, suffix="x"), "#0f172a"),
        ("POAS", fmt_num(s["poas"], 2, suffix="x"), "#0f172a"),
        ("Refund Rate", fmt_num(s["refund_rate_pct"], 2, suffix="%"), "#0f172a"),
        ("AOV (Net)", fmt_money(s["aov"], ccy), "#0f172a"),
        ("CAC", fmt_money(s["cac"], ccy), "#0f172a"),
    ]
    kpi_cards = "\n".join(
        f'<div class="kpi"><div class="kpi-label">{html.escape(k)}</div>'
        f'<div class="kpi-val" style="color:{color};">{html.escape(v)}</div></div>'
        for k, v, color in kpis
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ecommerce ROAS Guard Report</title>
<style>
  :root {{
    color-scheme: light;
    --bg: #f8fafc;
    --card: #ffffff;
    --border: #e2e8f0;
    --text: #0f172a;
    --muted: #475569;
    --rev: #2563eb;
    --spend: #f59e0b;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 24px;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.5;
  }}
  .wrap {{ max-width: 1080px; margin: 0 auto; }}
  header {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 20px 24px;
    margin-bottom: 18px;
  }}
  h1 {{ margin: 0 0 6px 0; font-size: 22px; }}
  .meta {{ color: var(--muted); font-size: 13px; }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 12px;
    margin-bottom: 18px;
  }}
  .kpi {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 14px 16px;
  }}
  .kpi-label {{ font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
  .kpi-val {{ font-size: 20px; font-weight: 700; margin-top: 4px; }}
  section {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 20px 24px;
    margin-bottom: 18px;
  }}
  h2 {{ margin: 0 0 14px 0; font-size: 16px; }}
  .legend {{ font-size: 12px; color: var(--muted); margin-bottom: 12px; }}
  .dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 4px; }}
  .bar-group {{ margin-bottom: 14px; }}
  .bar-label {{ display: flex; justify-content: space-between; font-size: 13px; font-weight: 600; margin-bottom: 4px; }}
  .bar-track {{ background: #e2e8f0; border-radius: 6px; height: 12px; overflow: hidden; margin-bottom: 2px; }}
  .bar-fill {{ height: 100%; border-radius: 6px; }}
  .bar-fill.rev {{ background: var(--rev); }}
  .bar-fill.spend {{ background: var(--spend); }}
  .bar-sub {{ font-size: 12px; color: var(--muted); margin-bottom: 6px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); vertical-align: top; }}
  th {{ background: #f1f5f9; font-weight: 600; }}
  .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; }}
  .badge.critical {{ background: #fee2e2; color: #991b1b; }}
  .badge.high {{ background: #ffedd5; color: #9a3412; }}
  .badge.medium {{ background: #fef3c7; color: #92400e; }}
  .badge.low {{ background: #e0f2fe; color: #075985; }}
  .badge.info {{ background: #f1f5f9; color: #334155; }}
  .pass-cell {{ color: #15803d; font-weight: 600; text-align: center; padding: 14px; }}
  footer {{ text-align: center; color: var(--muted); font-size: 12px; margin-top: 8px; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>Ecommerce ROAS Guard Dashboard</h1>
    <div class="meta">Source: {html.escape(report['source'] or 'in-memory')} | Rows: {report['row_count']} | Currency: {html.escape(report['currency'])}</div>
  </header>
  <div class="kpi-grid">{kpi_cards}</div>
  <section>
    <h2>Channel Net Revenue vs. Ad Spend</h2>
    <div class="legend"><span class="dot" style="background:var(--rev);"></span>Net Revenue &nbsp;&nbsp; <span class="dot" style="background:var(--spend);"></span>Ad Spend</div>
    {''.join(chart_rows)}
  </section>
  <section>
    <h2>Audit Flags</h2>
    <table>
      <thead><tr><th>Severity</th><th>Code</th><th>Scope</th><th>Value</th><th>Message</th></tr></thead>
      <tbody>{''.join(flag_rows_html)}</tbody>
    </table>
  </section>
  <footer>Generated offline by YouraLabs ecommerce-roas-guard (MIT License). Zero network calls.</footer>
</div>
</body>
</html>
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Audit ecommerce unit economics, ROAS/POAS, refunds, and inventory risk offline."
    )
    parser.add_argument("input", help="Path to CSV or JSON export file.")
    parser.add_argument(
        "--format",
        choices=("text", "md", "json", "html"),
        default="text",
        help="Output format (default: text).",
    )
    parser.add_argument(
        "--out",
        default="",
        help="Optional output file path (written as UTF-8).",
    )
    parser.add_argument(
        "--fail-on",
        choices=("critical", "high", "medium", "low", "info"),
        default="",
        help="Exit with code 1 if any flag meets or exceeds this severity.",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    input_path = Path(args.input)
    if not input_path.is_file():
        print(f"ERROR: Input file not found: {input_path}", file=sys.stderr)
        return 2

    try:
        rows, _ = load_rows(input_path)
    except Exception as exc:
        print(f"ERROR: Failed to parse input: {exc}", file=sys.stderr)
        return 2

    report = audit_data(rows, source_name=input_path.name)

    if args.format == "text":
        output = render_text(report)
    elif args.format == "md":
        output = render_markdown(report)
    elif args.format == "json":
        output = json.dumps(report, indent=2, ensure_ascii=True)
    else:
        output = render_html(report)

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output, encoding="utf-8")
    else:
        print(output)

    if args.fail_on:
        threshold = SEVERITY_ORDER[args.fail_on.upper()]
        if any(SEVERITY_ORDER[f["severity"]] >= threshold for f in report["flags"]):
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
