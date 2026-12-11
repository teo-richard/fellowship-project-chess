"""
Session-ending ratings in every time control: do players end sessions at round ratings?

The same question as rating_plots.py, but on every rated game in every pool instead
of sessions ending on a 10+0 panel game. The sample is the bunching sample
(02_analysis_bunching/bunching.py): sessions built from games/all_games_*.parquet
with 02_build_panel.py's add_sessions (a break > 10 min ends a session), dropping
sessions whose last game is a tournament / arena / swiss game, involves a bot, is
correspondence, has no rating change, or ends within 10 minutes of the end of the
data. Each session contributes the post-game rating of its last game, in that
game's own pool (bullet, blitz, ...), so the histogram stacks the pools.

Unlike the 10+0 panel, the raw games keep players rated exactly 1500, so new
accounts pile up around 1500. The 1450-1549 window is shaded and left out of the
last-two-digit plot (as in every estimate).

Figures (no regression):
  final_game_rating_post_bin10_all_pools_dNN.png  post-game rating, 10-point bins
  last_two_digits_final_all_pools_dNN.png         post-game rating mod 100

Input:  the session file (00_sessions/sessions.py: d04, or June-August with PANEL_SAMPLE=daily; paths and DAYS from 02_build_panel.py)
Output: zz_FELLOWSHIP PROJECT/01_eda/figures/

Usage:
  uv run "zz_FELLOWSHIP PROJECT/01_eda/rating_plots_all_pools.py"
"""

import importlib.util
import sys
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

# Reuse the bunching script's sample code (sessions, pool, post-game rating, drops).
# It parses command-line options when loaded, so load it with none (10-min cutoff).
_argv, sys.argv = sys.argv, sys.argv[:1]
_spec = importlib.util.spec_from_file_location(
    "bunching", HERE.parent / "02_analysis_bunching" / "bunching.py")
bunching = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bunching)
sys.argv = _argv

import plot_style  # noqa: E402  (bunching.py puts 02_eda on the path)
from plot_style import plt  # noqa: E402

DAYS = bunching.DAYS
DATES = bunching.DATES
FIG_DIR = HERE / "figures"
X_MIN, X_MAX = 400, 2800
WIDTH = 10
DIGITS_MIN = 500  # rating floor at 400 piles players up on 00
HOLE = (1450, 1549)  # new accounts start at 1500


def save(fig, name):
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    out = FIG_DIR / f"{name}_d{DAYS:02d}.png"
    fig.savefig(out, dpi=200, facecolor=plot_style.SURFACE)
    plt.close(fig)
    print(f"Wrote {out.relative_to(ROOT)}")


def histogram(values, pools):
    inside = values[(values >= X_MIN) & (values <= X_MAX)]
    fig, ax = plot_style.new_figure()
    fig.set_size_inches(11, 4.5)
    edges = np.arange(X_MIN, X_MAX + WIDTH + 1, WIDTH) - 0.5
    counts, _ = np.histogram(inside, bins=edges)
    starts = edges[:-1] + 0.5
    colors = np.where(starts % 100 == 0, plot_style.SERIES_2, plot_style.SERIES)
    ax.axvspan(HOLE[0] - 0.5, HOLE[1] + 0.5, color=plot_style.TEXT_MUTED, alpha=0.12, zorder=0,
               linewidth=0)
    ax.bar(edges[:-1], counts, width=WIDTH * 0.85, align="edge", color=colors, linewidth=0)
    for r in range(X_MIN, X_MAX + 1, 100):
        ax.axvline(r - 0.5, color=plot_style.TEXT_MUTED, linewidth=0.5, linestyle=":", zorder=0)
    ax.set_xlim(X_MIN, X_MAX)
    ax.set_xticks(range(X_MIN, X_MAX + 1, 200))
    share = ", ".join(f"{p} {n / len(values):.0%}" for p, n in pools)
    notes = [f"{len(values):,} sessions, every rated time control, {DATES}; "
             f"break > {bunching.QUIT_GAP_MIN} min ends a session.",
             f"Pool of the last game: {share}.",
             f"{WIDTH}-point bins; orange = the bin starting at a multiple of 100 "
             f"(e.g. 1600–{1600 + WIDTH - 1}); dotted lines at multiples of 100.",
             f"Shaded: {HOLE[0]}–{HOLE[1]}, left out of every estimate (new accounts start at 1500). "
             f"Not shown: {(values < X_MIN).sum():,} below {X_MIN}, "
             f"{(values > X_MAX).sum():,} above {X_MAX}."]
    plot_style.add_titles(ax, "Post-game rating in the last game of a session, all time controls",
                          notes, "Post-game rating (in the last game's own pool)",
                          "Number of sessions")
    save(fig, "final_game_rating_post_bin10_all_pools")


def last_two_digits(values):
    kept = values[(values >= DIGITS_MIN) & ~((values >= HOLE[0]) & (values <= HOLE[1]))]
    counts = np.bincount(kept % 100, minlength=100)
    low, high = counts[:10].sum(), counts[90:].sum()
    print(f"Last two digits: {len(kept):,} of {len(values):,} kept; x00–x09 {low:,} vs "
          f"x90–x99 {high:,} (ratio {low / high:.3f}); 00 = {counts[0] / counts.mean():.3f} "
          "× the mean digit")
    fig, ax = plot_style.new_figure()
    fig.set_size_inches(11, 4.5)
    colors = np.where(np.arange(100) < 10, plot_style.SERIES_2, plot_style.SERIES)
    ax.bar(np.arange(100), counts, width=0.85, color=colors, linewidth=0)
    ax.axhline(counts.mean(), color=plot_style.TEXT_MUTED, linewidth=0.8, linestyle="--")
    ax.text(99.5, counts.mean(), " uniform", color=plot_style.TEXT_MUTED, fontsize=8.5,
            va="center", ha="left")
    ax.set_xlim(-0.5, 99.5)
    ax.set_xticks(range(0, 100, 10), [f"{d:02d}" for d in range(0, 100, 10)])
    span = counts.max() - counts.min()
    ax.set_ylim(max(0, counts.min() - span), counts.max() + 0.15 * span)
    notes = [f"{len(kept):,} sessions, every rated time control, {DATES}. Pooled across "
             "centuries (1234 and 1834 both count as 34).",
             f"Left out: {(values < DIGITS_MIN).sum():,} below {DIGITS_MIN} (rating floor at 400) "
             f"and {((values >= HOLE[0]) & (values <= HOLE[1])).sum():,} from {HOLE[0]} to "
             f"{HOLE[1]} (new accounts start at 1500).",
             f"Orange = 00–09. x00–x09: {low:,}, x90–x99: {high:,} (ratio {low / high:.3f}). "
             "The y-axis does not start at zero."]
    plot_style.add_titles(ax, "Last two digits of the rating a session ends on, all time controls",
                          notes, "Last two digits of post-game rating", "Number of sessions")
    save(fig, "last_two_digits_final_all_pools")


def main():
    pg = bunching.player_games()
    last = bunching.drop_steps(pg.filter(pl.col("is_last")), "sessions")
    del pg
    values = last["post_elo"].to_numpy().astype(np.int64)
    pools = last["pool"].value_counts(sort=True).rows()
    print(f"{len(values):,} sessions; pools: {pools}")
    histogram(values, pools)
    last_two_digits(values)


if __name__ == "__main__":
    main()
