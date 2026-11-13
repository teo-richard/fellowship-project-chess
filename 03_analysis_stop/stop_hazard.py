"""
Stop hazard: after a game, does the chance that a player ends the session jump when
the post-game rating has just reached a round number R (600, 700, ..., 2500)?

Discrete-time hazard. Time = the game's position in the session. The risk set at
game j = every session still going at game j. Event: stop_ij = 1 if game j is the
last game of player i's session (next game starts more than QUIT_GAP_MIN minutes
after it ends). Method and choices: stop_hazard_analysis.md. Results:
stop_hazard_results.md. Checks not done yet: future_checks.md.

Equation (linear probability model, a regression discontinuity in the post-game
rating at R). d = post-game rating - nearest R, kept for -BW <= d <= BW-1:
  stop_ij = alpha_i + lambda_g(j) + tau * 1[d >= 0] + beta_1 * d + beta_2 * 1[d >= 0] * d
            + result_ij + pool_ij + R_ij + e_ij
  alpha_i   player fixed effect (absorbed by demeaning within player)
  lambda_g  game-in-session dummies 1, 2, ..., 19, 20+ (the baseline hazard)
  result    win / draw / loss; pool = rating pool; R = round-number dummies
tau = jump in the probability of stopping at the round number. Three columns:
(1) game-in-session dummies only, (2) + result, pool and R, (3) + player FE (main).
SEs clustered by player.

Sample: every rated player-game in every time control (sessions from
02_build_panel.py's player_games + add_sessions, as in bunching.py). Dropped: games
that are tournament/arena/swiss, involve a bot, are correspondence, or have no
rating change; every game of a session that starts within QUIT_GAP_MIN of the start
of the data (left-censored: earlier games may be missing); a session's last game
if it ends within QUIT_GAP_MIN of the end of the data (right-censored: we can't see
whether the player came back). R = 1500 is left out (new accounts start there), so
1450-1549 is never used. Players with one game in the sample add nothing once the
player FE is absorbed and are dropped from all three columns.

Input:  games/all_games_aug2026_dNN.parquet
Output: zz_FELLOWSHIP PROJECT/03_analysis_stop/figures/stop_hazard/stop_hazard_by_d_dNN_gapGG_bwBB.png
        (stop rate by d over the full window, raw and within-player); tables printed.

Usage:
  uv run "zz_FELLOWSHIP PROJECT/03_analysis_stop/stop_hazard.py"            # main: 10 min, bw 15
  uv run "zz_FELLOWSHIP PROJECT/03_analysis_stop/stop_hazard.py" --gap 30 --bw 25
"""

import argparse
import importlib.util
import sys
from datetime import timedelta
from pathlib import Path

import numpy as np
import polars as pl
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "02_eda"))
import plot_style  # noqa: E402
from plot_style import plt  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "build_panel", ROOT / "01_download_and_build" / "02_build_panel.py")
build_panel = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_panel)

_args = argparse.ArgumentParser()
_args.add_argument("--gap", type=int, default=10,
                   help="a break longer than this (minutes) ends the session = stopping")
_args.add_argument("--bw", type=int, default=15,
                   help="bandwidth: keep -bw <= d <= bw-1")
ARGS = _args.parse_args()

QUIT_GAP_MIN = ARGS.gap
build_panel.SESSION_GAP_MIN = QUIT_GAP_MIN  # add_sessions reads this global
BW = ARGS.bw
DAYS = build_panel.DAYS
DATES = "1 Aug 2026" if DAYS == 1 else f"1–{DAYS} Aug 2026"
TAG = f"d{DAYS:02d}_gap{QUIT_GAP_MIN}_bw{BW}"
FIG_DIR = Path(__file__).resolve().parent / "figures" / "stop_hazard"

ROUNDS = [r for r in range(600, 2501, 100) if r != 1500]  # same as bunching.py
HALF = 50  # window R-50 ... R+49
POOLS = ["ultrabullet", "bullet", "blitz", "rapid", "classical"]
G_CAP = 20  # game-in-session dummies 1 ... 19, 20+


def rating_pool(tc):
    """Lichess rating pool from a 'base+inc' time-control string (same as bunching.py)."""
    base = tc.str.split("+").list.get(0, null_on_oob=True).cast(pl.Int64, strict=False)
    inc = tc.str.split("+").list.get(1, null_on_oob=True).cast(pl.Int64, strict=False)
    est = base + 40 * inc
    return (pl.when(tc == "-").then(pl.lit("correspondence"))
            .when(est < 30).then(pl.lit("ultrabullet"))
            .when(est < 180).then(pl.lit("bullet"))
            .when(est < 480).then(pl.lit("blitz"))
            .when(est < 1500).then(pl.lit("rapid"))
            .when(est.is_not_null()).then(pl.lit("classical")))


def player_games():
    """Every player-game (all time controls) with sessions, pool, post-game rating and stop."""
    pg = build_panel.add_sessions(build_panel.player_games(build_panel.ALL_GAMES))
    diffs = pl.read_parquet(build_panel.ALL_GAMES,
                            columns=["game_id", "white_rating_diff", "black_rating_diff"])
    pg = pg.join(diffs, on="game_id", how="left").with_columns(
        rating_diff=pl.when(pl.col("color") == "white")
        .then(pl.col("white_rating_diff")).otherwise(pl.col("black_rating_diff")),
        pool=rating_pool(pl.col("time_control")),
        stop=(pl.col("game_in_session") == pl.col("session_n_games")).cast(pl.Int8),
        session_start=pl.col("start_utc").min().over("session_id"),
        player_id=pl.col("player").rank("dense").cast(pl.Int64) - 1,
    )
    return pg.select("player_id", "session_id", "game_in_session", "stop", "score", "pool",
                     "own_elo", "rating_diff", "end_utc", "session_start", "is_tournament",
                     "is_bot", "opp_is_bot").with_columns(
        post_elo=pl.col("own_elo") + pl.col("rating_diff"))


def drop_steps(df):
    """Apply the sample drops in order, printing how many player-games each removes."""
    gap = timedelta(minutes=QUIT_GAP_MIN)
    steps = [
        ("tournament / arena / swiss game", pl.col("is_tournament")),
        ("a bot played", pl.col("is_bot") | pl.col("opp_is_bot")),
        ("correspondence", pl.col("pool") == "correspondence"),
        ("no rating change or result recorded",
         pl.col("rating_diff").is_null() | pl.col("score").is_null()),
        (f"session starts within {QUIT_GAP_MIN} min of the start of the data (left-censored)",
         pl.col("session_start") < build_panel.DATA_START + gap),
        (f"last game ends within {QUIT_GAP_MIN} min of the end of the data (right-censored)",
         (pl.col("stop") == 1) & (pl.col("end_utc") > build_panel.DATA_END - gap)),
    ]
    print(f"\nplayer-games: {df.height:,}")
    for why, cond in steps:
        n = df.height
        df = df.filter(~cond.fill_null(False))
        print(f"  dropped {n - df.height:>11,}  {why}")
    print(f"  kept    {df.height:>11,}")
    return df


def add_window(df):
    """Nearest round number R and distance d of the post-game rating; keep R in ROUNDS."""
    r = ((pl.col("post_elo") + HALF) // 100) * 100
    return df.with_columns(R=r, d=pl.col("post_elo") - r).filter(
        pl.col("R").is_in(ROUNDS) & pl.col("pool").is_in(POOLS))


def dummies(s, levels):
    """0/1 columns for every level but the first (the reference)."""
    return np.column_stack([(s == v).astype(np.float64) for v in levels[1:]])


def design(df):
    """Regressor blocks: RD terms, game-in-session dummies, controls (result, pool, R)."""
    d = df["d"].to_numpy().astype(np.float64)
    above = (d >= 0).astype(np.float64)
    rd = np.column_stack([above, d / BW, above * d / BW])
    g = np.minimum(df["game_in_session"].to_numpy(), G_CAP)
    games = dummies(g, list(range(1, G_CAP + 1)))
    score = df["score"].to_numpy()
    result = np.column_stack([(score == 0.5), (score == 0.0)]).astype(np.float64)  # ref: win
    pools = [p for p in POOLS if (df["pool"] == p).any()]
    ctrl = np.hstack([result, dummies(df["pool"].to_numpy(), pools),
                      dummies(df["R"].to_numpy(), ROUNDS)])
    names_rd = ["1[d>=0] (tau)", "d/bw", "1[d>=0] x d/bw"]
    return rd, games, ctrl, names_rd


def demean(x, pid):
    """Subtract each player's mean from every column (absorbs the player FE)."""
    n_p = pid.max() + 1
    cnt = np.maximum(np.bincount(pid, minlength=n_p), 1)  # ids with no rows are never indexed
    if x.ndim == 1:
        return x - (np.bincount(pid, weights=x, minlength=n_p) / cnt)[pid]
    out = np.empty_like(x)
    for k in range(x.shape[1]):
        out[:, k] = x[:, k] - (np.bincount(pid, weights=x[:, k], minlength=n_p) / cnt)[pid]
    return out


def fit(y, X, pid):
    return sm.OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": pid})


def plot_by_d(full, rd_sample_coefs):
    """Stop rate by d over the whole window: raw, and within player (+ overall mean)."""
    d = full["d"].to_numpy()
    y = full["stop"].to_numpy().astype(np.float64)
    pid = full["player_id"].to_numpy()
    y_w = demean(y, pid) + y.mean()
    ds = np.arange(-HALF, HALF)
    idx = d + HALF
    cnt = np.bincount(idx, minlength=len(ds))
    raw = np.bincount(idx, weights=y, minlength=len(ds)) / cnt
    within = np.bincount(idx, weights=y_w, minlength=len(ds)) / cnt

    fig, ax = plot_style.new_figure()
    fig.set_size_inches(10, 4.5)
    ax.axvspan(-BW - 0.5, BW - 0.5, color=plot_style.GRID, alpha=0.5, zorder=0)
    ax.axvline(-0.5, color=plot_style.TEXT_MUTED, linewidth=0.8, linestyle=":")
    ax.plot(ds, raw, "o", ms=3.5, color=plot_style.SERIES, label="raw stop rate")
    ax.plot(ds, within, "o", ms=3.5, color=plot_style.SERIES_2,
            label="within player")
    # local-linear lines through the within-player bin means inside the bandwidth
    for side in (ds < 0, ds >= 0):
        m = side & (ds >= -BW) & (ds <= BW - 1)
        b = np.polyfit(ds[m], within[m], 1)
        xs = np.array([ds[m].min(), ds[m].max()])
        ax.plot(xs, np.polyval(b, xs), color=plot_style.SERIES_2, linewidth=2)
    ax.set_xlim(-HALF - 0.5, HALF - 0.5)
    ax.legend(frameon=False, fontsize=8.5, loc="lower right")
    tau, se = rd_sample_coefs
    notes = [f"{full.height:,} player-games, all time controls, {DATES}; stop = next game starts "
             f"> {QUIT_GAP_MIN} min later. Stacked over R = {ROUNDS[0]}–{ROUNDS[-1]} (no 1500).",
             f"Grey band = bandwidth d = −{BW} … {BW - 1}; lines are linear fits to the orange bin "
             f"means on each side. Main estimate (player FE): τ = {tau:.4f} (SE {se:.4f}).",
             "Within player = player's mean stop rate removed, overall mean added back. "
             "The y-axis does not start at zero."]
    plot_style.add_titles(ax, "Players are more likely to stop just after reaching a round number",
                          notes, "Post-game rating minus nearest round number R (d)",
                          "Share of games after which the player stops")
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    out = FIG_DIR / f"stop_hazard_by_d_{TAG}.png"
    fig.savefig(out, dpi=200, facecolor=plot_style.SURFACE)
    plt.close(fig)
    print(f"Wrote {out.relative_to(ROOT)}")


def main():
    print(f"Building sessions from {build_panel.ALL_GAMES.name} "
          f"(break > {QUIT_GAP_MIN} min ends a session) ...", flush=True)
    pg = player_games()
    print(f"{pg.height:,} player-games, {pg['session_id'].n_unique():,} sessions")
    full = add_window(drop_steps(pg))
    del pg
    print(f"In a window (R = {ROUNDS[0]}–{ROUNDS[-1]}, no 1500): {full.height:,} player-games, "
          f"stop rate {full['stop'].mean():.4f}")

    s = full.filter((pl.col("d") >= -BW) & (pl.col("d") <= BW - 1))
    n_before = s.height
    s = s.filter(pl.len().over("player_id") > 1)
    s = s.with_columns(player_id=pl.col("player_id").rank("dense").cast(pl.Int64) - 1)
    pid = s["player_id"].to_numpy()
    print(f"Bandwidth d = −{BW} … {BW - 1}: {n_before:,} player-games; dropped "
          f"{n_before - s.height:,} from players with one game here; kept {s.height:,} "
          f"from {pid.max() + 1:,} players, {s['session_id'].n_unique():,} sessions")

    y = s["stop"].to_numpy().astype(np.float64)
    d = s["d"].to_numpy()
    base = y[d < 0].mean()
    print(f"Stop rate: below R (d < 0) {base:.4f}, at or above R {y[d >= 0].mean():.4f}; "
          f"at d = −1: {y[d == -1].mean():.4f}, at d = 0: {y[d == 0].mean():.4f}")

    rd, games, ctrl, names_rd = design(s)
    del s
    cols = {
        "(1) game dummies": np.hstack([np.ones((len(y), 1)), rd, games]),
        "(2) + result, pool, R": np.hstack([np.ones((len(y), 1)), rd, games, ctrl]),
    }
    res = {}
    for name, X in cols.items():
        print(f"Fitting {name} ...", flush=True)
        r = fit(y, X, pid)
        res[name] = (r.params[1:4], r.bse[1:4], r.nobs)
        if name.startswith("(2)"):
            k = 1 + 3 + games.shape[1]
            print(f"  draw {r.params[k]:+.4f} ({r.bse[k]:.4f}), "
                  f"loss {r.params[k + 1]:+.4f} ({r.bse[k + 1]:.4f}) vs win")
        del X
    print("Fitting (3) + player FE (main) ...", flush=True)
    X = demean(np.hstack([rd, games, ctrl]), pid)
    r = fit(demean(y, pid), X, pid)
    res["(3) + player FE (main)"] = (r.params[:3], r.bse[:3], r.nobs)
    k = 3 + games.shape[1]
    print(f"  draw {r.params[k]:+.4f} ({r.bse[k]:.4f}), "
          f"loss {r.params[k + 1]:+.4f} ({r.bse[k + 1]:.4f}) vs win")
    g_coef = r.params[3:3 + games.shape[1]]
    print("  game-in-session dummies (vs game 1): "
          + ", ".join(f"{j}: {c:+.3f}" for j, c in zip(range(2, G_CAP + 1), g_coef)))
    del X

    print(f"\nRD at R (bandwidth {BW}, local linear, uniform kernel); SEs clustered by player")
    print(f"  {'':<26}" + "".join(f"{n:>26}" for n in res))
    for i, nm in enumerate(names_rd):
        print(f"  {nm:<26}" + "".join(f"{p[i]:>+15.4f} ({b[i]:.4f})" for p, b, _ in res.values()))
    print(f"  {'N':<26}" + "".join(f"{int(n):>26,}" for _, _, n in res.values()))
    tau, se = res["(3) + player FE (main)"][0][0], res["(3) + player FE (main)"][1][0]
    print(f"\nMain: tau = {tau:.4f} (SE {se:.4f}) = {100 * tau:.2f} pp; "
          f"{100 * tau / base:.1f}% of the stop rate below R ({base:.4f})")

    plot_by_d(full, (tau, se))


if __name__ == "__main__":
    main()
