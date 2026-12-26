"""The three README figures: Sharpe and drawdown against the sleeve weight, real
returns in each inflation regime, and hedged against unhedged in Poland. Descriptive only: no test is run here, and
the numbers behind each figure are written beside it as CSV."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from .analysis import Sample  # noqa: E402

# Reference palette of the dataviz method (light): categorical slots 1-3, validated all-pairs; B is context gray.
INK, INK2, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"
COLORS = {"B": "#7a7a7a", "L": "#257de0", "T": "#f47230", "M": "#00b894", "cash": "#7a7a7a"}
NAMES = {"B": "B (60/40)", "L": "+ long-only", "T": "+ trend", "M": "+ mix", "cash": "+ cash"}
LINES = {"cash": "cash", "L": "L_static", "T": "T_static", "M": "M_static"}  # figure 1, the benchmark first

plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "axes.titlesize": 10, "axes.titleweight": "bold",
    "axes.titlecolor": INK, "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.8, "axes.axisbelow": True, "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.dpi": 200,
})


def _end_labels(ax, items: list[tuple[float, float, str]], fontsize: float = 8.0, gap: float = 1.25) -> None:
    """Direct labels just right of line ends, pushed apart vertically so they never overlap. Call after the layout
    is final (tight_layout), since it works in display units."""
    fig = ax.figure
    fig.canvas.draw()
    px = [(ax.transData.transform((x, y)), text) for x, y, text in items]
    order = sorted(range(len(px)), key=lambda i: px[i][0][1])
    need = gap * fontsize * fig.dpi / 72.0
    placed: dict[int, float] = {}
    last = -1e9
    for i in order:
        y = max(px[i][0][1], last + need)
        placed[i] = y
        last = y
    for i, (xy, text) in enumerate(px):
        dy = (placed[i] - xy[1]) * 72.0 / fig.dpi
        leader = {"arrowprops": {"arrowstyle": "-", "color": INK2, "lw": 0.6, "shrinkA": 0, "shrinkB": 3}} \
            if abs(dy) > 3 else {}
        ax.annotate(text, (items[i][0], items[i][1]), xytext=(9 if leader else 5, dy), textcoords="offset points",
                    va="center", fontsize=fontsize, color=INK, annotation_clip=False, **leader)


def _pct(ax, axis="y", decimals=0):
    fmt = matplotlib.ticker.PercentFormatter(1.0, decimals=decimals)
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


# ------------------------------------------------------------------------------------------ figure 1

def weights_table(grids: dict[str, pd.DataFrame], modes: dict[str, str]) -> pd.DataFrame:
    """Sharpe and maximum drawdown of B + w S (static scaling) for cash and for each sleeve S, by weight w and sample;
    w = 0 is B. Read from the scored grid.csv and cash.csv files."""
    rows = []
    for label, g in grids.items():
        b = g[g["variant"] == "B"].iloc[0]
        for k, name in LINES.items():
            rows.append({"sample": label, "sleeve": k, "weight": 0.0, "sharpe": b["sharpe"],
                         "max_drawdown": b["max_drawdown"]})
            sub = g[(g["sleeve"] == name) & (g["mode"] == modes[label])]
            for r in sub.itertuples():
                rows.append({"sample": label, "sleeve": k, "weight": r.weight, "sharpe": r.sharpe,
                             "max_drawdown": r.max_drawdown})
    t = pd.DataFrame(rows)
    t["sample"] = pd.Categorical(t["sample"], categories=list(grids), ordered=True)
    return t.sort_values(["sample", "sleeve", "weight"], kind="stable").reset_index(drop=True)


def figure_weights(t: pd.DataFrame, path: Path) -> None:
    samples = list(dict.fromkeys(t["sample"]))
    fig, axes = plt.subplots(2, len(samples), figsize=(10, 5.6), sharex=True)
    ends: dict[tuple[int, int], list] = {}
    for j, smp in enumerate(samples):
        for i, (col, title) in enumerate((("sharpe", "Sharpe ratio"), ("max_drawdown", "Maximum drawdown"))):
            ax = axes[i, j]
            ax.axvspan(0.09, 0.11, color="#f2f2f2", zorder=0)
            for k in LINES:
                d = t[(t["sample"] == smp) & (t["sleeve"] == k)]
                look = {"lw": 1.5, "ls": (0, (4, 2)), "zorder": 2} if k == "cash" else \
                    {"lw": 2, "marker": "o", "ms": 4.5, "zorder": 3, "markeredgecolor": SURFACE, "markeredgewidth": 1}
                ax.plot(d["weight"], d[col], color=COLORS[k], **look)
                ends.setdefault((i, j), []).append((d["weight"].iloc[-1], d[col].iloc[-1],
                                                    NAMES[k].replace("+ ", "")))
            ax.plot([0], [t[(t["sample"] == smp) & (t["weight"] == 0)][col].iloc[0]], "o", color=COLORS["B"],
                    ms=6, zorder=4, markeredgecolor=SURFACE, markeredgewidth=1)
            if i == 0:
                ax.set_title(smp, loc="left")
            if j == 0:
                ax.set_ylabel(title)
            if col == "max_drawdown":
                _pct(ax)
                ax.invert_yaxis()
                ax.set_xlabel("Weight of the commodity sleeve")
            ax.set_xlim(-0.01, 0.29)
            ax.set_xticks([0, 0.05, 0.10, 0.15, 0.20])
            _pct(ax, "x")
    fig.suptitle("B + w \u00d7 sleeve against the same weight in cash (static scaling; grey dot = B, band = 10%)",
                 x=0.01, ha="left", fontsize=10, color=INK)
    fig.text(0.01, 0.005, "Drawdown axis inverted: higher is a smaller loss. Poland: USD exposure hedged. "
             "Source: results/*/grid.csv and cash.csv.", fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.02, 1, 0.96))
    for (i, j), items in ends.items():
        _end_labels(axes[i, j], items)
    fig.savefig(path)
    plt.close(fig)


# ------------------------------------------------------------------------------------------ figure 2

def regime_table(samples: dict[str, Sample]) -> pd.DataFrame:
    """Annualised mean real return of B, B + 10% L and B + 10% T in each inflation regime of each sample."""
    rows = []
    for label, s in samples.items():
        mode = "hedged" if s.inp.is_pln else "usd"
        w = s.cfg.headline_weight
        series = {"B": s.real(s.baseline()), "L": s.real(s.with_sleeve("L_static", w, mode)),
                  "T": s.real(s.with_sleeve("T_static", w, mode))}
        for r in s.regime_table().itertuples():
            if r.peak < s.months[0] or r.start > s.months[-1]:
                continue
            lo, hi = max(r.start, s.months[0]), min(r.peak, s.months[-1])
            row = {"sample": label, "regime": f"{lo} to {hi}", "months": int(len(pd.period_range(lo, hi))),
                   "peak_inflation": float(r.peak_inflation)}
            for k, x in series.items():
                row[k] = float(x.loc[lo:hi].mean() * 12)
            rows.append(row)
    return pd.DataFrame(rows)


def figure_regimes(t: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(10, 4.4))
    x = np.arange(len(t))
    width = 0.26
    for i, k in enumerate("BLT"):
        bars = ax.bar(x + (i - 1) * width, t[k], width * 0.92, color=COLORS[k], label=NAMES[k] + (" 10%" if k != "B"
                      else ""), zorder=3)
        for b, v in zip(bars, t[k]):
            ax.annotate(f"{v:+.0%}", (b.get_x() + b.get_width() / 2, v), xytext=(0, 3 if v >= 0 else -3),
                        textcoords="offset points", ha="center", va="bottom" if v >= 0 else "top", fontsize=7,
                        color=INK2)
    ax.axhline(0, color=INK2, lw=0.8, zorder=2)
    labels = [f"{r.sample}\n{r.regime}\n(peak {r.peak_inflation:.0%})" for r in t.itertuples()]
    ax.set_xticks(x, labels, fontsize=7.5)
    ax.grid(axis="x", visible=False)
    ax.yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(0.05))
    _pct(ax)
    ax.set_ylabel("Real return, % a year")
    ax.set_title("Real returns in each inflation regime (trough-to-peak, inflation of 5% or more)", loc="left")
    ax.legend(ncol=3, loc="upper right", fontsize=8)
    fig.text(0.01, 0.005, "Annualised mean of monthly real returns; Poland hedged, in PLN against Polish HICP. "
             "Source: figures/data/regimes.csv.", fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(path)
    plt.close(fig)


# ------------------------------------------------------------------------------------------ figure 3

def hedge_tables(s: Sample) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Poland: cumulative value of B, B + 10% L hedged and unhedged, and their return over each of B's crises."""
    w = s.cfg.headline_weight
    r = pd.DataFrame({"B": s.baseline(), "hedged": s.with_sleeve("L_static", w, "hedged"),
                      "unhedged": s.with_sleeve("L_static", w, "unhedged")}).dropna()
    cum = (1 + r).cumprod()
    rows = []
    for c in s.crisis_table().itertuples():
        seg = r.loc[c.start:c.trough]
        rows.append({"crisis": f"{c.start} to {c.trough}", "months": len(seg),
                     **{k: float((1 + seg[k]).prod() - 1) for k in r.columns}})
    return cum, pd.DataFrame(rows, columns=["crisis", "months", *r.columns])


def figure_hedge(cum: pd.DataFrame, crises: pd.DataFrame, path: Path) -> None:
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.2), gridspec_kw={"width_ratios": [1.35, 1]})
    colors = {"B": COLORS["B"], "hedged": COLORS["L"], "unhedged": COLORS["T"]}
    names = {"B": "B (60/40)", "hedged": "+10% long-only, USD hedged", "unhedged": "+10% long-only, unhedged"}
    t = cum.index.to_timestamp()
    for k in cum.columns:
        a1.plot(t, cum[k], color=colors[k], lw=2 if k != "B" else 1.5, label=names[k])
    a1.set_xlim(t[0], t[-1] + pd.Timedelta(days=1500))
    a1.set_xticks([pd.Timestamp(f"{y}-01-01") for y in range(2002, 2027, 4)], [str(y) for y in range(2002, 2027, 4)])
    a1.set_title("Value of 1 PLN, 2002-2026", loc="left")
    a1.legend(loc="upper left", fontsize=8)
    x = np.arange(len(crises))
    width = 0.26
    if crises.empty:
        a2.text(0.5, 0.5, "no drawdown of B reached 10%", transform=a2.transAxes, ha="center", color=INK2)
    for i, k in enumerate(cum.columns if len(crises) else []):
        bars = a2.bar(x + (i - 1) * width, crises[k], width * 0.92, color=colors[k], zorder=3)
        for b, v in zip(bars, crises[k]):
            a2.annotate(f"{v:.0%}", (b.get_x() + b.get_width() / 2, v), xytext=(0, -3), textcoords="offset points",
                        ha="center", va="top", fontsize=6.5, color=INK2)
    a2.axhline(0, color=INK2, lw=0.8, zorder=2)
    a2.set_xticks(x, [c.replace(" to ", "\nto ") for c in crises["crisis"]], fontsize=7.5)
    a2.grid(axis="x", visible=False)
    _pct(a2)
    a2.set_title("Return over each crisis of B", loc="left")
    fig.text(0.01, 0.005, "Crises: B's drawdowns of 10% or more, start to trough. Source: figures/data/hedge_*.csv.",
             fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    xe = matplotlib.dates.date2num(t[-1])
    short = {"B": "B", "hedged": "hedged", "unhedged": "unhedged"}
    _end_labels(a1, [(xe, cum[k].iloc[-1], f"{cum[k].iloc[-1]:.2f} {short[k]}") for k in cum.columns], fontsize=7.5)
    fig.savefig(path)
    plt.close(fig)


def write_all(grids: dict[str, pd.DataFrame], modes: dict[str, str], samples: dict[str, Sample],
              poland: Sample, folder: Path) -> list[Path]:
    data = folder / "data"
    data.mkdir(parents=True, exist_ok=True)
    out = []
    wt = weights_table(grids, modes)
    wt.to_csv(data / "weights.csv", index=False)
    figure_weights(wt, p := folder / "fig1_weights.png")
    out += [data / "weights.csv", p]
    rt = regime_table(samples)
    rt.to_csv(data / "regimes.csv", index=False)
    figure_regimes(rt, p := folder / "fig2_regimes.png")
    out += [data / "regimes.csv", p]
    cum, crises = hedge_tables(poland)
    cum.to_csv(data / "hedge_cumulative.csv")
    crises.to_csv(data / "hedge_crises.csv", index=False)
    figure_hedge(cum, crises, p := folder / "fig3_hedge_poland.png")
    out += [data / "hedge_cumulative.csv", data / "hedge_crises.csv", p]
    return out
