"""Static figures for the README and memo. Every number comes from reports/results.json."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

from . import config as c

INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
COLOR = {"mens": "#257de0", "womens": "#f47230", "none": "#8a8a8a"}
GROUP_ORDER = ["mens_only", "womens_only", "both"]

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10.5, "text.color": INK, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": INK, "axes.edgecolor": GRID, "axes.spines.top": False,
    "axes.spines.right": False, "axes.spines.left": False, "axes.grid": True, "axes.grid.axis": "x",
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True, "ytick.major.size": 0,
    "xtick.major.size": 0, "figure.dpi": 100, "savefig.dpi": 170, "figure.facecolor": "white",
})


def _finish(fig, name, title, subtitle, top):
    fig.text(0.012, 0.985, title, fontsize=14, fontweight="semibold", va="top")
    fig.text(0.012, 0.985 - 0.33 / fig.get_figheight(), subtitle, fontsize=10, color=MUTED, va="top")
    fig.tight_layout(rect=(0, 0, 1, top))
    c.FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(c.FIGURES / f"{name}.png")
    plt.close(fig)


def _dot(ax, y, r, color, scale=1.0, label=None, lo="lo", hi="hi", mid="diff"):
    ax.plot([r[lo] * scale, r[hi] * scale], [y, y], color=color, lw=2.2, solid_capstyle="round", zorder=3)
    ax.plot(r[mid] * scale, y, "o", ms=9, color=color, mec="white", mew=1.6, zorder=4)
    if label:
        ax.annotate(label, (r[mid] * scale, y), xytext=(0, 9), textcoords="offset points", ha="center", fontsize=10)


def _zero(ax):
    ax.axvline(0, color=MUTED, lw=1.5, ls=(0, (6, 4)), zorder=2)


def money(v):
    return f"{'−' if v < 0 else ''}${abs(v):,.0f}"


def effects(r):
    e = pd.DataFrame(r["effects"])
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.5), sharey=True)
    spec = [("spend", 1, "Spend per customer ($)", "+${:.2f}"), ("visit", 100, "Visit rate (points)", "+{:.1f}"),
            ("conversion", 100, "Conversion rate (points)", "+{:.2f}")]
    for ax, (metric, scale, label, fmt) in zip(axes, spec):
        for y, arm in enumerate(["womens", "mens"]):
            row = e[(e.metric == metric) & (e.arm == arm)].iloc[0]
            _dot(ax, y, row, COLOR[arm], scale, fmt.format(row["diff"] * scale))
        _zero(ax)
        ax.set_xlabel(label)
        ax.set_ylim(-0.5, 1.6)
        ax.set_xlim(left=-0.08 * ax.get_xlim()[1])
    axes[0].set_yticks([0, 1], [c.ARMS["womens"], c.ARMS["mens"]])
    _finish(fig, "effects", "Both emails beat no email on every metric; the men's email does more",
            "Difference from the no-email group over two weeks, with 95% intervals. Dashed line: no effect.", 0.84)


def policies(r):
    b, a = pd.DataFrame(r["policy_b"]).set_index("policy"), pd.DataFrame(r["policy_all"]).set_index("policy")
    order = ["selective", "womens_all", "mens_all", "matched"]
    fig, ax = plt.subplots(figsize=(10.5, 4.3))
    for y, key in enumerate(order):
        _dot(ax, y + 0.16, b.loc[key], COLOR["mens"], mid="profit")
        _dot(ax, y - 0.16, a.loc[key], COLOR["none"], mid="profit")
        for off, t in ((0.16, b), (-0.16, a)):
            ax.annotate(money(t.loc[key, "profit"]), (t.loc[key, "hi"], y + off), xytext=(8, 0),
                        textcoords="offset points", va="center")
    _zero(ax)
    ax.set_yticks(range(len(order)), [b.loc[k, "label"] for k in order])
    ax.set_xlabel("Profit per 1,000 customers against sending nothing ($)")
    ax.plot([], [], "o-", color=COLOR["mens"], label="Half B only (held out from policy design)")
    ax.plot([], [], "o-", color=COLOR["none"], label="All 64,000 customers")
    ax.legend(loc="upper center", bbox_to_anchor=(0.4, -0.17), ncol=2, frameon=False)
    _finish(fig, "policies", "Matching the email to past purchases does not clearly beat the men's email for everyone",
            f"95% bootstrap intervals. Assumes a {c.BASE_MARGIN:.0%} margin and ${c.BASE_COST:.2f} per send; neither is in the data.", 0.87)


def sensitivity(r):
    from .policy import PolicyValue
    pv = PolicyValue(pd.read_csv(c.CELLS_CSV))
    g = pv.grid()
    g = g[g.policy == "mens_all"]
    v, lo, hi = (g.pivot(index="margin", columns="cost", values=k) for k in ("profit", "lo", "hi"))
    cmap = LinearSegmentedColormap.from_list("d", ["#dc3c3d", "#efefef", "#257de0"])
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    ax.imshow(v, cmap=cmap, norm=TwoSlopeNorm(0, -500, 500), aspect="auto")
    for i in range(v.shape[0]):
        for j in range(v.shape[1]):
            x, clear = v.iat[i, j], lo.iat[i, j] > 0 or hi.iat[i, j] < 0
            ax.text(j, i, money(x) + ("" if clear else "\nuncertain"), ha="center", va="center",
                    color="white" if abs(x) > 330 else INK, fontsize=10.5 if clear else 9.5)
    ax.set_xticks(range(v.shape[1]), [f"${k:.2f}" for k in v.columns])
    ax.set_yticks(range(v.shape[0]), [f"{m:.0%}" for m in v.index])
    ax.set_xticks(np.arange(-.5, v.shape[1]), minor=True)
    ax.set_yticks(np.arange(-.5, v.shape[0]), minor=True)
    ax.grid(False)
    ax.grid(which="minor", color="white", lw=2)
    ax.tick_params(which="minor", length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xlabel("All-in cost per send (assumption)")
    ax.set_ylabel("Margin on spend (assumption)")
    _finish(fig, "sensitivity", "The men's email pays when sends are cheap; at $0.50 it loses at every margin tested",
            "Profit per 1,000 customers, men's email to everyone, all 64,000 customers. “Uncertain”: the 95% interval includes zero.", 0.88)


def segments(r):
    s = pd.DataFrame(r["segment_effects_b"])
    s = s[(s.segment == "affinity") & (s.arm == "womens")]
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.6), sharey=True)
    for ax, metric, scale, label, fmt in [(axes[0], "visit", 100, "Extra visits (points)", "{:+.1f}"),
                                          (axes[1], "spend", 1, "Extra spend per customer ($)", "{:+.2f}")]:
        for y, g in enumerate(reversed(GROUP_ORDER)):
            row = s[(s.metric == metric) & (s.level == g)].iloc[0]
            _dot(ax, y, row, COLOR["womens"], scale, fmt.format(row["diff"] * scale))
        _zero(ax)
        ax.set_xlabel(label)
        ax.set_ylim(-0.5, 2.6)
    axes[0].set_yticks(range(3), [f"Bought {c.AFFINITY[g].lower()}" for g in reversed(GROUP_ORDER)])
    _finish(fig, "segments", "The women's email draws visits from past women's buyers; a spend gap is not shown",
            "Women's email against no email, Half B only, 95% intervals.", 0.84)


def build_all(r):
    for f in (effects, policies, sensitivity, segments):
        f(r)
