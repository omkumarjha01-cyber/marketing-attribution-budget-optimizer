"""
Generate 3 crisp, executive-grade PNG charts in docs/images/ directly from
data/clean/verified_summary.json for embedding in README.md.
"""

from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = ROOT / "data" / "clean"
IMG_DIR = ROOT / "docs" / "images"
IMG_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.9,
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": "#FFFFFF",
})

NAVY = "#0F172A"
BLUE = "#2563EB"
TEAL = "#0D9488"
SLATE = "#94A3B8"
RED = "#DC2626"
AMBER = "#D97706"
PURPLE = "#7C3AED"
GREEN = "#16A34A"


def chart_attribution_shift(data):
    # Focus on the 4 paid acquisition channels on left, credit shift % on all 5 on right
    chs_all = sorted(data["channels"], key=lambda x: x["credit_shift_pct"], reverse=True)
    paid = [c for c in chs_all if c["channel_name"] != "Email Marketing"]
    paid = sorted(paid, key=lambda x: x["roas_time_decay"], reverse=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), dpi=160)
    fig.patch.set_facecolor("#FFFFFF")

    # Panel 1: Last-Touch vs Time-Decay ROAS (Paid Channels)
    names = [c["channel_name"] for c in paid]
    lt = [c["roas_last_touch"] for c in paid]
    td = [c["roas_time_decay"] for c in paid]
    y = np.arange(len(names))
    h = 0.35

    b1 = ax1.barh(y + h / 2, lt, height=h, color=SLATE, label="Last-Touch ROAS")
    b2 = ax1.barh(y - h / 2, td, height=h, color=BLUE, label="Time-Decay ROAS (Multi-Touch)")
    ax1.axvline(1.0, color=RED, linestyle="--", linewidth=1.1, alpha=0.75, label="1.0x Break-Even")
    ax1.set_yticks(y)
    ax1.set_yticklabels(names, fontsize=10.5, fontweight="bold", color=NAVY)
    ax1.invert_yaxis()
    ax1.set_xlabel("Return on Ad Spend (ROAS)", fontsize=10, color="#334155", fontweight="bold")
    ax1.set_title("Paid Channels: Last-Touch vs. Time-Decay ROAS", fontsize=12, fontweight="bold", color=NAVY, pad=12)
    ax1.set_xlim(0, max(max(lt), max(td)) * 1.24)
    ax1.grid(axis="x", linestyle=":", alpha=0.5)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="lower right", frameon=True, fontsize=8.8)

    for bar in b1:
        w = bar.get_width()
        ax1.text(w + 0.1, bar.get_y() + bar.get_height() / 2, f"{w:.2f}x", va="center", fontsize=9, color="#475569")
    for bar in b2:
        w = bar.get_width()
        ax1.text(w + 0.1, bar.get_y() + bar.get_height() / 2, f"{w:.2f}x", va="center", fontsize=9.2, fontweight="bold", color=BLUE)

    # Panel 2: Attribution Credit Shift % (Time-Decay vs Last-Touch)
    s_names = [c["channel_name"] for c in chs_all]
    shifts = [c["credit_shift_pct"] for c in chs_all]
    colors = [GREEN if v >= 0 else RED for v in shifts]
    y2 = np.arange(len(s_names))

    bars = ax2.barh(y2, shifts, height=0.55, color=colors, alpha=0.9)
    ax2.axvline(0, color=NAVY, linewidth=1.0)
    ax2.set_yticks(y2)
    ax2.set_yticklabels(s_names, fontsize=10.5, fontweight="bold", color=NAVY)
    ax2.invert_yaxis()
    ax2.set_xlabel("Credit Shift % (Time-Decay vs. Last-Touch)", fontsize=10, color="#334155", fontweight="bold")
    ax2.set_title("Attribution Credit Shift % (Upper vs. Bottom Funnel)", fontsize=12, fontweight="bold", color=NAVY, pad=12)
    ax2.set_xlim(-120, max(shifts) * 1.28)
    ax2.grid(axis="x", linestyle=":", alpha=0.5)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    for bar, v in zip(bars, shifts):
        offset = 12 if v >= 0 else -12
        ha = "left" if v >= 0 else "right"
        sign = "+" if v >= 0 else ""
        ax2.text(v + offset, bar.get_y() + bar.get_height() / 2, f"{sign}{v:.1f}%", va="center", ha=ha, fontsize=9.5, fontweight="bold", color=GREEN if v >= 0 else RED)

    fig.suptitle("Multi-Touch Attribution Impact: Why Last-Touch Misallocates Marketing Budget", fontsize=13.5, fontweight="bold", color=NAVY, y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out = IMG_DIR / "01_attribution_roas_shift.png"
    fig.savefig(out, dpi=160)
    plt.close(fig)
    print("Saved:", out)


def chart_monthly_trend(data):
    mo = data["monthly"]
    months = [m["month_name"] for m in mo]
    spend = [m["spend"] / 1000.0 for m in mo]
    rev = [m["revenue"] / 1000.0 for m in mo]
    mer = [m["mer_roas"] for m in mo]

    x = np.arange(len(months))
    w = 0.38

    fig, ax1 = plt.subplots(figsize=(12.5, 4.8), dpi=160)
    b_rev = ax1.bar(x - w / 2, rev, width=w, color=BLUE, alpha=0.92, label="Closed CRM Revenue ($K)")
    b_sp = ax1.bar(x + w / 2, spend, width=w, color=SLATE, alpha=0.9, label="Ad Spend ($K)")

    ax1.set_xticks(x)
    ax1.set_xticklabels(months, fontsize=10, fontweight="bold", color=NAVY)
    ax1.set_ylabel("Amount ($ Thousands)", fontsize=10, fontweight="bold", color="#334155")
    ax1.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}K"))
    ax1.set_ylim(0, max(rev) * 1.22)
    ax1.grid(axis="y", linestyle=":", alpha=0.5)
    ax1.spines["top"].set_visible(False)

    for bar in b_rev:
        h = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width() / 2, h + 10, f"${h:.0f}K", ha="center", va="bottom", fontsize=8, color=NAVY, fontweight="bold")

    ax2 = ax1.twinx()
    ax2.plot(x, mer, color=TEAL, marker="o", linewidth=2.6, markersize=6, label="Blended MER / ROAS (x)")
    ax2.set_ylabel("Blended MER (ROAS)", fontsize=10, fontweight="bold", color=TEAL)
    ax2.set_ylim(0, max(mer) * 1.48)
    ax2.yaxis.set_major_formatter(mtick.StrMethodFormatter("{x:.1f}x"))
    ax2.spines["top"].set_visible(False)

    for xi, m_val in zip(x, mer):
        ax2.text(
            xi, m_val + 0.25, f"{m_val:.2f}x", ha="center", va="bottom",
            fontsize=8.2, color=TEAL, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.18", facecolor="#FFFFFF", edgecolor="none", alpha=0.82)
        )

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True, ncol=3, fontsize=9)

    ax1.set_title(r"FY 2025 Monthly Ad Spend vs. Revenue & Blended MER (\$1.20M Spend $\rightarrow$ \$5.25M Revenue | 4.38x MER)", fontsize=12.3, fontweight="bold", color=NAVY, pad=14)
    plt.tight_layout()
    out = IMG_DIR / "02_monthly_spend_revenue_mer.png"
    fig.savefig(out, dpi=160)
    plt.close(fig)
    print("Saved:", out)


def chart_wasted_and_fatigue(data):
    wasted = [c for c in data["campaigns"] if c["roas_time_decay"] < 1.0]
    wasted = sorted(wasted, key=lambda x: x["total_spend"], reverse=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), dpi=160)

    # Panel 1: 7 Wasted Campaigns
    short_names = [c["campaign_name"].replace("_2025", "").replace("_", " ") for c in wasted]
    spends = [c["total_spend"] / 1000.0 for c in wasted]
    roases = [c["roas_time_decay"] for c in wasted]
    y = np.arange(len(short_names))

    bars = ax1.barh(y, spends, height=0.58, color=RED, alpha=0.86)
    ax1.set_yticks(y)
    ax1.set_yticklabels(short_names, fontsize=9.2, fontweight="bold", color=NAVY)
    ax1.invert_yaxis()
    ax1.set_xlabel("Wasted Annual Spend ($ Thousands)", fontsize=10, fontweight="bold", color="#334155")
    ax1.xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}K"))
    ax1.set_xlim(0, max(spends) * 1.48)
    ax1.set_title("7 Sub-1.0x Campaigns Burning $314.6K (26.2% Budget)", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
    ax1.grid(axis="x", linestyle=":", alpha=0.5)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    for bar, sp, r_val in zip(bars, spends, roases):
        ax1.text(sp + 1.0, bar.get_y() + bar.get_height() / 2, f"${sp:.1f}K  ({r_val:.2f}x ROAS)", va="center", fontsize=8.8, fontweight="bold", color="#991B1B")

    # Panel 2: Creative Fatigue Curve
    bands = ["01-15 Days", "16-30 Days", "31-45 Days", "46-60 Days", "61+ Days (Fatigued)"]
    short_bands = ["1-15d", "16-30d", "31-45d", "46-60d", "61+d\n(Fatigued)"]
    ch_styles = [
        ("Meta Ads", BLUE, "o"),
        ("YouTube Ads", RED, "s"),
        ("LinkedIn Ads", PURPLE, "^"),
    ]
    x = np.arange(len(bands))
    for ch, col, mk in ch_styles:
        vals = []
        for b in bands:
            rec = next((r for r in data["creative_fatigue"] if r["channel_name"] == ch and r["creative_age_band"] == b), None)
            vals.append(rec["ctr_pct"] if rec else 0.0)
        ax2.plot(x, vals, marker=mk, linewidth=2.5, markersize=7, color=col, label=ch)
        y_off = -0.14 if ch == "LinkedIn Ads" else 0.08
        ax2.text(x[0], vals[0] + y_off, f"{vals[0]:.2f}%", ha="center", fontsize=8.5, color=col, fontweight="bold")
        ax2.text(x[-1], vals[-1] + (0.08 if ch != "LinkedIn Ads" else -0.14), f"{vals[-1]:.2f}%", ha="center", fontsize=8.5, color=col, fontweight="bold")

    ax2.axvspan(2.5, 4.3, color="#FEE2E2", alpha=0.45, label="Fatigue Zone (>45 Days)")
    ax2.axvline(2.5, color=AMBER, linestyle="--", linewidth=1.2)
    ax2.set_xticks(x)
    ax2.set_xticklabels(short_bands, fontsize=9.5, fontweight="bold", color=NAVY)
    ax2.set_ylabel("Average Click-Through Rate (CTR %)", fontsize=10, fontweight="bold", color="#334155")
    ax2.yaxis.set_major_formatter(mtick.StrMethodFormatter("{x:.1f}%"))
    ax2.set_ylim(0, 2.2)
    ax2.set_title("Creative Fatigue: 35%-54% CTR Drop After Day 45", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
    ax2.grid(axis="y", linestyle=":", alpha=0.5)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(loc="upper right", frameon=True, fontsize=8.8)

    fig.suptitle("Actionable Profit Levers: Wasted Spend Leakage & Ad Creative Fatigue ($458K Combined Impact)", fontsize=13, fontweight="bold", color=NAVY, y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out = IMG_DIR / "03_wasted_spend_and_creative_fatigue.png"
    fig.savefig(out, dpi=160)
    plt.close(fig)
    print("Saved:", out)


def main():
    with open(CLEAN_DIR / "verified_summary.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    chart_attribution_shift(data)
    chart_monthly_trend(data)
    chart_wasted_and_fatigue(data)


if __name__ == "__main__":
    main()
