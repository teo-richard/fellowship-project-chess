"""
Rating plots: do players end sessions at round ratings (1500, 1600, ...)?

If players stop once they reach a round number, the rating they finish on should
bunch just above each multiple of 100.

1. Rating in the last game of each session (histograms over the rating itself).
   Sample: sessions (from the thesis 10+0 panel) whose last game, counting every
   time control, is a 10+0 game that is a panel row (game_in_session ==
   session_n_games). Sessions that end in another time control are left out,
   because that game's rating belongs to a different Lichess pool (blitz, ...).
   Two ratings for that game:
     pre-game   own_elo, the rating shown before the game
     post-game  own_elo + rating change from the game (white/black_rating_diff in
                games/all_games_*.parquet), the rating the player stops on

2. Last two digits of the post-game rating (post_elo mod 100), pooled across
   centuries (1234 and 1834 both count as 34):
     every game    one value per 10+0 panel row (player-game)
     snapshot      one value per player: the post-game rating after their most
                   recent 10+0 panel game, i.e. the latest rating we observe
   Ratings below 500 are left out (Lichess's floor of 400 piles players up on 00),
   and so are ratings from 1450 to 1549 (the 1500 hole below). Dropping a full
   century's width around 1500 keeps every last-two-digit value equally exposed.

Caveat: the panel drops games where either player was rated exactly 1500, so the
pre-game histogram has a hole at 1500, and post-game ratings near 1500 are thinned.

Input:  data/panel_10_0_aug2026_dNN_gapG.parquet, games/all_games_aug2026_dNN.parquet
Output (in zz_FELLOWSHIP PROJECT/01_eda/figures/):
  final_game_rating_post_dNN.png         post-game rating, 1-point bins
  final_game_rating_pre_dNN.png          pre-game rating, 1-point bins
  final_game_rating_post_bin10_dNN.png   post-game rating, 10-point bins
  final_game_rating_pre_bin10_dNN.png    pre-game rating, 10-point bins
  last_two_digits_all_games_dNN.png      post-game last two digits, every game
  last_two_digits_snapshot_dNN.png       post-game last two digits, latest per player
The 10-point bins start at multiples of 10 (1500-1509, 1510-1519, ...); the bin
starting at each multiple of 100 is drawn in a second colour. In the last-two-digit
plots, 00-09 is drawn in that second colour.

Usage:
  uv run "zz_FELLOWSHIP PROJECT/01_eda/rating_plots.py"
"""

import importlib.util
import sys
from pathlib import Path

import numpy as np
import polars as pl

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "02_eda"))
import plot_style  # noqa: E402
from plot_style import plt  # noqa: E402

# 02's settings and file paths (its name starts with a digit, so it can't be
# imported the normal way).
_spec = importlib.util.spec_from_file_location(
    "build_panel", ROOT / "01_download_and_build" / "02_build_panel.py")
build_panel = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_panel)

DAYS = build_panel.DAYS
if build_panel.PANEL_SAMPLE == "d04":
    DATES = "1 Aug 2026" if DAYS == 1 else f"1–{DAYS} Aug 2026"
else:
    DATES = (f"{build_panel.DAILY_START.day} {build_panel.DAILY_START:%b} – "
             f"{build_panel.DAILY_END.day} {build_panel.DAILY_END:%b %Y}")
FIG_DIR = Path(__file__).resolve().parent / "figures"
X_MIN, X_MAX = 400, 2800  # plotted range; ratings outside are counted in the subtitle
DIGITS_MIN = 500  # last-two-digit plots: drop ratings below this (floor at 400)
HOLE = (1450, 1549)  # last-two-digit plots: drop this window around the 1500 hole


def player_games():
    """Every 10+0 panel row with its pre- and post-game rating."""
    panel = pl.read_parquet(build_panel.PANEL_OUT, columns=[
        "player", "session_id", "game_id", "start_utc", "color", "own_elo",
        "game_in_session", "session_n_games"])
    # only 10+0 games that started in the data's days (the daily _late files hold others too)
    diffs = (pl.scan_parquet(build_panel.ALL_GAMES)
             .filter(pl.col("start_utc").is_between(build_panel.DATA_START, build_panel.DATA_END,
                                                    closed="left")
                     & (pl.col("time_control") == "600+0"))
             .select("game_id", "white_rating_diff", "black_rating_diff").collect())
    return panel.join(diffs, on="game_id", how="left").with_columns(
        rating_diff=pl.when(pl.col("color") == "white")
        .then(pl.col("white_rating_diff")).otherwise(pl.col("black_rating_diff"))
    ).with_columns(post_elo=pl.col("own_elo") + pl.col("rating_diff"))


def save(fig, name):
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    out = FIG_DIR / f"{name}_d{DAYS:02d}.png"
    fig.savefig(out, dpi=200, facecolor=plot_style.SURFACE)
    plt.close(fig)
    print(f"Wrote {out.relative_to(ROOT)}")


def histogram(values, n_sessions_total, n_missing, label, name, width=1):
    """Histogram of integer ratings in bins of `width` points, [k*width, (k+1)*width)."""
    inside = values[(values >= X_MIN) & (values <= X_MAX)]
    fig, ax = plot_style.new_figure()
    fig.set_size_inches(11, 4.5)
    edges = np.arange(X_MIN, X_MAX + width + 1, width) - 0.5
    counts, _ = np.histogram(inside, bins=edges)
    starts = edges[:-1] + 0.5
    if width == 1:
        ax.bar(starts, counts, width=1, color=plot_style.SERIES, linewidth=0)
    else:
        # bins starting at a multiple of 100 (x00 to x00 + width - 1) in a second colour
        round_bin = starts % 100 == 0
        colors = np.where(round_bin, plot_style.SERIES_2, plot_style.SERIES)
        ax.bar(edges[:-1], counts, width=width * 0.85, align="edge", color=colors, linewidth=0)
    for r in range(X_MIN, X_MAX + 1, 100):
        ax.axvline(r - 0.5, color=plot_style.TEXT_MUTED, linewidth=0.5, linestyle=":", zorder=0)
    ax.set_xlim(X_MIN, X_MAX)
    ax.set_xticks(range(X_MIN, X_MAX + 1, 200))
    notes = [f"{len(values):,} sessions whose last game is a 10+0 panel game "
             f"(of {n_sessions_total:,} sessions with a 10+0 panel game), {DATES}.",
             ("1-point bins" if width == 1 else
              f"{width}-point bins; orange = the bin starting at a multiple of 100 "
              f"(e.g. 1500–{1500 + width - 1})") + "; dotted lines at multiples of 100.",
             f"Not shown: {(values < X_MIN).sum():,} below {X_MIN}, "
             f"{(values > X_MAX).sum():,} above {X_MAX}"
             + (f", {n_missing:,} with no recorded rating change." if n_missing else ".")]
    if name.endswith("pre"):
        notes[-1] += " The panel drops games with a player rated exactly 1500 (hole at 1500)."
    plot_style.add_titles(ax, f"{label} rating in the last game of a session", notes,
                          f"{label} rating (10+0, Lichess rapid pool)", "Number of sessions")
    save(fig, name)


def last_two_digits(ratings, unit, title, name):
    """Histogram of rating mod 100, pooled across centuries, with a uniform reference line."""
    n_all = len(ratings)
    kept = ratings[(ratings >= DIGITS_MIN) & ~((ratings >= HOLE[0]) & (ratings <= HOLE[1]))]
    counts = np.bincount(kept % 100, minlength=100)
    low, high = counts[:10].sum(), counts[90:].sum()
    print(f"{title}: {len(kept):,} of {n_all:,} kept; "
          f"x00–x09 {low:,} vs x90–x99 {high:,} (ratio {low / high:.3f}); "
          f"00 = {counts[0] / counts.mean():.3f} × the mean digit")

    fig, ax = plot_style.new_figure()
    fig.set_size_inches(11, 4.5)
    colors = np.where(np.arange(100) < 10, plot_style.SERIES_2, plot_style.SERIES)
    ax.bar(np.arange(100), counts, width=0.85, color=colors, linewidth=0)
    ax.axhline(counts.mean(), color=plot_style.TEXT_MUTED, linewidth=0.8, linestyle="--")
    ax.text(99.5, counts.mean(), " uniform", color=plot_style.TEXT_MUTED, fontsize=8.5,
            va="center", ha="left")
    ax.set_xlim(-0.5, 99.5)
    ax.set_xticks(range(0, 100, 10), [f"{d:02d}" for d in range(0, 100, 10)])
    # zoom the y-axis on the variation; bars start well above zero
    span = counts.max() - counts.min()
    ax.set_ylim(max(0, counts.min() - span), counts.max() + 0.15 * span)
    notes = [f"{len(kept):,} {unit}, {DATES}. Pooled across centuries "
             "(1234 and 1834 both count as 34).",
             f"Left out: {(ratings < DIGITS_MIN).sum():,} below {DIGITS_MIN} (rating floor at 400) "
             f"and {((ratings >= HOLE[0]) & (ratings <= HOLE[1])).sum():,} from {HOLE[0]} to "
             f"{HOLE[1]} (the panel drops games with a player rated exactly 1500).",
             f"Orange = 00–09. x00–x09: {low:,}, x90–x99: {high:,} (ratio {low / high:.3f}). "
             "The y-axis does not start at zero."]
    plot_style.add_titles(ax, title, notes, "Last two digits of post-game rating (10+0)",
                          f"Number of {unit.split(' ')[0]}")
    save(fig, name)


def main():
    games = player_games()
    n_sessions = games["session_id"].n_unique()

    # 1. last game of each session
    last = games.filter(pl.col("game_in_session") == pl.col("session_n_games"))
    post = last["post_elo"].drop_nulls().to_numpy()
    n_missing = last["post_elo"].null_count()
    print(f"{n_sessions:,} sessions in the panel; {len(last):,} end on a 10+0 panel game; "
          f"{n_missing:,} of those have no rating change")
    print(f"Rating change in the last game: mean {last['rating_diff'].mean():+.2f}, "
          f"median {last['rating_diff'].median():+.0f}")
    pre = last["own_elo"].to_numpy()
    for width, suffix in [(1, ""), (10, "_bin10")]:
        histogram(post, n_sessions, n_missing, "Post-game", f"final_game_rating_post{suffix}", width)
        histogram(pre, n_sessions, 0, "Pre-game", f"final_game_rating_pre{suffix}", width)

    # 2. last two digits: every game, and each player's latest rating
    rated = games.filter(pl.col("post_elo").is_not_null())
    print(f"{len(games):,} panel games; {games['post_elo'].null_count():,} have no rating change")
    last_two_digits(rated["post_elo"].to_numpy(), "player-games (10+0 panel rows)",
                    "Last two digits of the rating after each game", "last_two_digits_all_games")
    snapshot = rated.sort("start_utc").group_by("player").last()
    last_two_digits(snapshot["post_elo"].to_numpy(),
                    "players (rating after their most recent 10+0 panel game)",
                    "Last two digits of each player's most recent rating",
                    "last_two_digits_snapshot")


if __name__ == "__main__":
    main()
