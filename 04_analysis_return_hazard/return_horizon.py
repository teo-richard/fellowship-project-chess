"""
Return horizon model: among players who stopped, are those whose session ended just
above a round number R (600, 700, ..., 2500) less likely to be back within 1, 6 or 24
hours than those whose session ended just below it?

Spell = time from the end of a session's last game to the start of the player's next
game (any pool; --event pool: the same pool). For each horizon h, only spells the data
can follow for at least h are used (the session ended at least h before the data end),
so the outcome has no censoring. Doc and results: return_horizon.md. Shared method:
return_hazard_analysis.md. Shared sample and fit: return_common.py.

Equation (LPM, RD in the post-game rating of the session's last game at R;
d = rating - nearest R, -BW <= d <= BW-1), for h = 1, 6, 24 h:
  1[back within h]_s = alpha_i + tau * 1[d >= 0] + beta_1 * d + beta_2 * 1[d >= 0] * d
                       + hour_x_date + result + pool + R + games_in_session
                       + log(session minutes) + net session rating change + e_s
and the same with y = min(minutes away, 24 h) (restricted mean time away) among spells
followed for 24 h. alpha_i = player FE (absorbed by demeaning); controls partialled
out (Frisch-Waugh); SEs clustered by player. This conditions on stopping, so it
describes the stoppers (return_unconditional.py does not condition).

Sample: return_common.py (the stop_hazard.py drops; R = 1500 left out).

Input:  the session file (00_sessions/sessions.py: d04, or June-August with PANEL_SAMPLE=daily)
Output: zz_FELLOWSHIP PROJECT/04_analysis_return_hazard/figures/return_horizon/return_within_by_d_TAG.png
        (share back within 1 / 6 / 24 h at each d, raw and within player);
        TAG = dNN_gapGG_bwBB (+ _pool). Tables printed.

Usage:
  uv run "zz_FELLOWSHIP PROJECT/04_analysis_return_hazard/return_horizon.py"   # main
  uv run "zz_FELLOWSHIP PROJECT/04_analysis_return_hazard/return_horizon.py" --gap 30
  uv run "zz_FELLOWSHIP PROJECT/04_analysis_return_hazard/return_horizon.py" --event pool
"""

import numpy as np
import polars as pl

import return_common as rc
from return_common import plot_style, plt

HORIZONS = [h for h in (60, 360, 1440) if h > rc.QUIT_GAP_MIN]
RMST_CAP = 1440


def horizons(sb):
    """Back within h for each horizon, and the restricted mean time away up to 24 h."""
    res = {}
    for h in HORIZONS:
        s = sb.filter(pl.col("C") >= h)
        y = (s["G"] <= h).fill_null(False).to_numpy()
        res[f"back within {rc.fmt_min(h)}"] = rc.fit_rd(s, y, spell=True)
    s = sb.filter(pl.col("C") >= RMST_CAP)
    y = s["G"].fill_null(RMST_CAP).clip(upper_bound=RMST_CAP).to_numpy()
    res[f"mean min away, capped at {rc.fmt_min(RMST_CAP)}"] = rc.fit_rd(s, y, spell=True)
    return res


def plot_within_by_d(sp, res):
    """Share of spells back within 1 / 6 / 24 h at each d, raw and within player."""
    fig, axes = plt.subplots(len(HORIZONS), 1, figsize=(10, 3.2 * len(HORIZONS) + 1),
                             facecolor=plot_style.SURFACE, sharex=True)
    axes = np.atleast_1d(axes)
    ds = np.arange(-rc.HALF, rc.HALF)
    for ax, h in zip(axes, HORIZONS):
        rc.style(ax)
        s = sp.filter(pl.col("C") >= h)
        y = (s["G"] <= h).fill_null(False).to_numpy().astype(np.float64)
        pid = s["player_id"].rank("dense").cast(pl.Int64).to_numpy() - 1
        y_w = rc.demean(y.copy(), pid) + y.mean()
        idx = s["d"].to_numpy() + rc.HALF
        cnt = np.bincount(idx, minlength=len(ds))
        raw = np.bincount(idx, weights=y, minlength=len(ds)) / cnt
        within = np.bincount(idx, weights=y_w, minlength=len(ds)) / cnt
        ax.axvspan(-rc.BW - 0.5, rc.BW - 0.5, color=plot_style.GRID, alpha=0.5, zorder=0)
        ax.axvline(-0.5, color=plot_style.TEXT_MUTED, linewidth=0.8, linestyle=":")
        ax.plot(ds, raw, "o", ms=3, color=plot_style.SERIES, label="raw")
        ax.plot(ds, within, "o", ms=3, color=plot_style.SERIES_2, label="within player")
        for side in (ds < 0, ds >= 0):
            m = side & (ds >= -rc.BW) & (ds <= rc.BW - 1)
            b = np.polyfit(ds[m], within[m], 1)
            xs = np.array([ds[m].min(), ds[m].max()])
            ax.plot(xs, np.polyval(b, xs), color=plot_style.SERIES_2, linewidth=2)
        r = res[f"back within {rc.fmt_min(h)}"]
        ax.set_title(f"Back within {rc.fmt_min(h)}   ({s.height:,} spells followed ≥ "
                     f"{rc.fmt_min(h)}; RD with controls and player FE: τ = {r['tau']:+.4f}, "
                     f"SE {r['se']:.4f})", loc="left", color=plot_style.TEXT, fontsize=10)
        ax.set_ylabel("Share", color=plot_style.TEXT_MUTED, fontsize=10)
    axes[0].legend(frameon=False, fontsize=8.5, loc="lower right")
    axes[-1].set_xlabel("Post-game rating of the session's last game minus nearest round "
                        "number R (d)", color=plot_style.TEXT_MUTED, fontsize=10)
    fig.suptitle("How soon players come back after a session that ended near a round number",
                 x=0.01, ha="left", fontweight="bold", fontsize=12, color=plot_style.TEXT)
    fig.text(0.01, 0.955,
             f"Sessions ending {rc.DATES}, all time controls; a session ends at a break > "
             f"{rc.QUIT_GAP_MIN} min; back = starts {rc.EVENT_TEXT}. Stacked over R = "
             f"{rc.ROUNDS[0]}–{rc.ROUNDS[-1]} (no 1500).\nGrey band = bandwidth d = −{rc.BW} … "
             f"{rc.BW - 1}; lines = linear fits to the orange bin means on each side.\n"
             "Within player = player's mean removed, overall mean added back. "
             "y-axes do not start at zero.",
             color=plot_style.TEXT_MUTED, fontsize=8.5, va="top", linespacing=1.4)
    rc.save(fig, "return_within_by_d", rect=(0, 0, 1, 0.91))


def main():
    sp = rc.spells(rc.load(pl.col("stop") == 1))
    for h in HORIZONS:
        s = sp.filter(pl.col("C") >= h)
        print(f"  followed >= {rc.fmt_min(h)}: {s.height:,}; back within {rc.fmt_min(h)}: "
              f"{(s['G'] <= h).fill_null(False).mean():.3f}")
    res = horizons(sp.filter(rc.IN_BW))
    rc.print_table("Horizon model: spells followed at least h (conditional on stopping)", res)
    plot_within_by_d(sp, res)


if __name__ == "__main__":
    main()
