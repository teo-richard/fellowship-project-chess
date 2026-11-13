"""
Diagram of the stop-hazard RD: what tau, beta_1 and beta_2 mean.

Question: how do the coefficients of the RD in stop_hazard.py map onto the two
fitted lines?

Equation (stop_hazard.py, controls left out), with d scaled per bandwidth (15 points):
  stop = a + tau * 1[d >= 0] + beta_1 * d + beta_2 * 1[d >= 0] * d
  below R:        a          + beta_1 * d
  at/above R:    (a + tau)   + (beta_1 + beta_2) * d
tau = gap between the two lines at d = 0; beta_1 = slope below R; beta_2 = change in
slope above R, so the gap between the right-hand line and the left line continued
past R is tau + beta_2 * d.

The slopes and the jump are the column-3 (player FE) estimates of the main run
(d04, 10-minute quitting cutoff, bw 15; stop_hazard_results.md):
tau = 0.0451, beta_1 = -0.0117, beta_2 = -0.0114 (per 15 points). The level is
not identified with player FE, so the left line is drawn to end at 0.310, the raw
stop rate at d = -1. Re-enter the numbers if the main run changes. No data is read.

Input:  none (estimates typed in below)
Output: zz_FELLOWSHIP PROJECT/03_analysis_stop/figures/stop_hazard/rd_diagram_d04_gap10_bw15.png

Usage:
  uv run "zz_FELLOWSHIP PROJECT/03_analysis_stop/rd_diagram.py"
"""

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "02_eda"))
import plot_style  # noqa: E402
from plot_style import plt  # noqa: E402

FIG_DIR = Path(__file__).resolve().parent / "figures" / "stop_hazard"  # it explains stop_hazard.py's RD
TAG = "d04_gap10_bw15"  # the run the estimates come from

BW = 15
TAU, BETA1, BETA2 = 0.0451, -0.0117, -0.0114  # column 3, per BW points
A = 0.310  # display level: raw stop rate at d = -1


def left(d):
    return A + BETA1 * d / BW


def right(d):
    return A + TAU + (BETA1 + BETA2) * d / BW


def main():
    fig, ax = plot_style.new_figure()
    fig.set_size_inches(8, 5)
    muted, ink = plot_style.TEXT_MUTED, plot_style.TEXT
    blue, orange = plot_style.SERIES, plot_style.SERIES_2

    dl = np.linspace(-BW, 0, 50)
    dr = np.linspace(0, BW - 1, 50)
    ax.axvline(0, color=muted, linewidth=0.8, linestyle=":")
    ax.plot(dl, left(dl), color=blue, linewidth=2.5)
    ax.plot(dr, left(dr), color=blue, linewidth=1.5, linestyle="--")
    ax.plot(dr, right(dr), color=orange, linewidth=2.5)

    # Line labels
    ax.text(-14.5, left(-14.5) + 0.004, "below R:  a + β₁·d", color=blue, fontsize=10)
    ax.text(2, right(2) + 0.004, "at or above R:  (a + τ) + (β₁ + β₂)·d",
            color=orange, fontsize=10)
    ax.text(8.5, left(8.5) - 0.006, "left line continued past R\n(what β₁ alone predicts)",
            color=blue, fontsize=8.5, ha="center", va="top")

    # tau: the gap at d = 0
    ax.annotate("", xy=(0.3, right(0)), xytext=(0.3, left(0)),
                arrowprops=dict(arrowstyle="<->", color=ink, lw=1.2))
    ax.text(0.7, (left(0) + right(0)) / 2, f"τ = {TAU:.3f}\njump at R",
            color=ink, fontsize=10, va="center")

    # gap at d = 14: tau + beta_2 * d
    d_end = BW - 1
    ax.annotate("", xy=(d_end, right(d_end)), xytext=(d_end, left(d_end)),
                arrowprops=dict(arrowstyle="<->", color=muted, lw=1))
    ax.text(d_end - 0.4, (left(d_end) + right(d_end)) / 2,
            f"gap = τ + β₂·d\n= {TAU + BETA2 * d_end / BW:.3f} at d = {d_end}",
            color=muted, fontsize=8.5, va="center", ha="right")

    # Slope triangles
    def slope_triangle(x0, f, run, label, color, below):
        x1 = x0 + run
        ax.plot([x0, x1, x1], [f(x0), f(x0), f(x1)], color=color, linewidth=0.8)
        ax.text(x1 + 0.3, (f(x0) + f(x1)) / 2 + (0 if below else 0), label,
                color=color, fontsize=9, va="center")

    slope_triangle(-12, left, 5, f"slope β₁ = {BETA1:.4f}\nper 15 points", blue, True)
    slope_triangle(4, right, 5,
                   f"slope β₁ + β₂ = {BETA1 + BETA2:.4f}\n(β₂ = {BETA2:.4f} is the change)",
                   orange, False)

    ax.set_xlim(-BW - 0.5, BW + 0.5)
    ax.set_ylim(0.29, 0.37)
    ax.set_xticks([-15, -10, -5, 0, 5, 10, 14])
    plot_style.add_titles(
        ax, "How the RD coefficients map onto the two fitted lines",
        ["Slopes and jump: column-3 estimates (player FE), d04, 10-minute cutoff, bandwidth 15.",
         "Level set for display (left line ends at 0.310, the raw stop rate at d = −1)."],
        "d = post-game rating − R", "Probability of stopping after the game")

    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    out = FIG_DIR / f"rd_diagram_{TAG}.png"
    fig.savefig(out, dpi=200, facecolor=plot_style.SURFACE)
    plt.close(fig)
    print(f"Wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
