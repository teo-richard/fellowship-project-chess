"""
Shared code for the three return models in this folder (not a model itself):
  return_horizon.py        back within 1 / 6 / 24 h, and minutes away capped at 24 h
  return_hazard_by_bin.py  discrete-time hazard of coming back, one LPM per bin of time away
  return_unconditional.py  every game, 1[next game starts > t later]: no conditioning on stopping

What is here: the command-line options (all three scripts take the same ones), the
sample (sessions, drops, time to the next game, window around R), the RD fit with
player FE, and printing / plot helpers. Shared method: return_hazard_analysis.md;
each model's doc: return_horizon.md, return_hazard_by_bin.md, return_unconditional.md.

Options (parsed on import, so every script has them):
  --gap    a break longer than this (minutes) ends the session (default 10)
  --bw     bandwidth: keep -bw <= d <= bw-1 (default 15)
  --event  any: the event is the next game in any pool (default); pool: the next game
           in the same rating pool

Sample: as ../03_analysis_stop/stop_hazard.py. Every rated player-game in every
time control (sessions from 02_build_panel.py's player_games + add_sessions). Dropped:
tournament/arena/swiss games, games with a bot, correspondence, games with no rating
change or result, every game of a session that starts within QUIT_GAP_MIN of the
start of the data, and a session's last game if it ends within QUIT_GAP_MIN of the end
of the data. The next game (the event) can be any game, including the dropped kinds:
coming back to play at all. R = 1500 is left out (new accounts start there).

Input: games/all_games_aug2026_dNN.parquet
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
from plot_style import plt  # noqa: E402,F401  (re-exported for the scripts)

_spec = importlib.util.spec_from_file_location(
    "build_panel", ROOT / "01_download_and_build" / "02_build_panel.py")
build_panel = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_panel)

_args = argparse.ArgumentParser()
_args.add_argument("--gap", type=int, default=10,
                   help="a break longer than this (minutes) ends the session = stopping")
_args.add_argument("--bw", type=int, default=15, help="bandwidth: keep -bw <= d <= bw-1")
_args.add_argument("--event", choices=["any", "pool"], default="any",
                   help="event = next game in any pool, or next game in the same pool")
ARGS = _args.parse_args()

QUIT_GAP_MIN = ARGS.gap
build_panel.SESSION_GAP_MIN = QUIT_GAP_MIN  # add_sessions reads this global
BW = ARGS.bw
EVENT = ARGS.event
DAYS = build_panel.DAYS
DATES = "1 Aug 2026" if DAYS == 1 else f"1–{DAYS} Aug 2026"
TAG = f"d{DAYS:02d}_gap{QUIT_GAP_MIN}_bw{BW}" + ("_pool" if EVENT == "pool" else "")
# each model saves to its own folder, named after the script being run: figures/<script>/
FIG_DIR = Path(__file__).resolve().parent / "figures" / Path(sys.argv[0]).stem

ROUNDS = [r for r in range(600, 2501, 100) if r != 1500]  # same as bunching.py
HALF = 50  # window R-50 ... R+49
POOLS = ["ultrabullet", "bullet", "blitz", "rapid", "classical"]
G_CAP = 20  # game-in-session dummies 1 ... 19, 20+
CUTS = [c for c in (10, 20, 30, 60, 90, 120, 360, 1440) if c > QUIT_GAP_MIN]
EVENT_TEXT = "any game" if EVENT == "any" else "a game in the same pool"
SAMPLE_NOTE = [  # two subtitle lines, so they fit the figure width
    f"{DATES}, all time controls; a break > {QUIT_GAP_MIN} min ends a session; "
    f"back = starts {EVENT_TEXT}.",
    f"Bandwidth d = −{BW} … {BW - 1}; R = {ROUNDS[0]}–{ROUNDS[-1]} without 1500."]


def fmt_min(m):
    if np.isinf(m):
        return "∞"
    return f"{m / 60:g} h" if m >= 360 else f"{m:g} min"


def rating_pool(tc):
    """Lichess rating pool from a 'base+inc' time-control string (same as stop_hazard.py)."""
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
    """Every player-game with sessions, pool, post-game rating, stop, and time to the next game.

    G = minutes from the game's end to the start of the player's next game (any pool, or
    the same pool with --event pool); null if there is none in the data. C = minutes
    from the game's end to the end of the data (the longest G we could see).
    """
    pg = build_panel.add_sessions(build_panel.player_games(build_panel.ALL_GAMES))
    diffs = pl.read_parquet(build_panel.ALL_GAMES,
                            columns=["game_id", "white_rating_diff", "black_rating_diff"])
    pg = pg.select("game_id", "player", "color", "start_utc", "end_utc", "time_control",
                   "session_id", "game_in_session", "session_n_games", "score", "own_elo",
                   "is_tournament", "is_bot", "opp_is_bot")
    pg = pg.join(diffs, on="game_id", how="left").with_columns(
        rating_diff=pl.when(pl.col("color") == "white")
        .then(pl.col("white_rating_diff")).otherwise(pl.col("black_rating_diff")),
        pool=rating_pool(pl.col("time_control")),
    ).drop("white_rating_diff", "black_rating_diff", "color", "time_control")
    # add_sessions sorted rows by player and start time; window shifts follow that order
    nxt = (pl.col("start_utc").shift(-1).over(["player", "pool"]) if EVENT == "pool"
           else pl.col("start_utc").shift(-1).over("player"))
    pg = pg.with_columns(
        stop=(pl.col("game_in_session") == pl.col("session_n_games")).cast(pl.Int8),
        session_start=pl.col("start_utc").min().over("session_id"),
        net_change=pl.col("rating_diff").fill_null(0).sum().over(["session_id", "pool"]),
        G=(nxt - pl.col("end_utc")).dt.total_seconds() / 60,
        C=(pl.lit(build_panel.DATA_END) - pl.col("end_utc")).dt.total_seconds() / 60,
        hour=((pl.col("end_utc") - pl.lit(build_panel.DATA_START)).dt.total_seconds() // 3600)
        .cast(pl.Int32),
        player_id=pl.col("player").rank("dense").cast(pl.Int64) - 1,
        post_elo=pl.col("own_elo") + pl.col("rating_diff"),
    ).with_columns(
        session_min=(pl.col("end_utc") - pl.col("session_start")).dt.total_seconds() / 60,
    )
    return pg.drop("player", "game_id", "start_utc")


def drop_steps(df):
    """The sample drops of stop_hazard.py, in order, printing how many each removes."""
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
    return df.drop("is_tournament", "is_bot", "opp_is_bot", "session_start", "end_utc")


def add_window(df):
    """Nearest round number R and distance d of the post-game rating; keep R in ROUNDS."""
    r = ((pl.col("post_elo") + HALF) // 100) * 100
    return df.with_columns(R=r, d=(pl.col("post_elo") - r).cast(pl.Int64)).filter(
        pl.col("R").is_in(ROUNDS) & pl.col("pool").is_in(POOLS))


def load():
    """Every kept player-game whose post-game rating is in a window around some R."""
    print(f"Building sessions from {build_panel.ALL_GAMES.name} (break > {QUIT_GAP_MIN} min "
          f"ends a session; event = next game in {EVENT} pool) ...", flush=True)
    full = add_window(drop_steps(player_games()))
    print(f"In a window (R = {ROUNDS[0]}–{ROUNDS[-1]}, no 1500): {full.height:,} player-games")
    return full


IN_BW = (pl.col("d") >= -BW) & (pl.col("d") <= BW - 1)


def spells(full):
    """Session ends in a window (one per spell away), with censoring and time-away numbers."""
    sp = full.filter(pl.col("stop") == 1)
    T = sp["G"]
    print(f"\nSpells (session ends) in a window: {sp.height:,}; next game seen "
          f"before the data end: {T.is_not_null().mean():.3f}")
    q = T.drop_nulls()
    print("  time away for observed returns, p10/p25/p50/p75/p90 (min): "
          + " / ".join(f"{q.quantile(p):.0f}" for p in (0.1, 0.25, 0.5, 0.75, 0.9)))
    print(f"  in the bandwidth d = −{BW} … {BW - 1}: {sp.filter(IN_BW).height:,} spells")
    return sp


def dummies(s, levels):
    """0/1 columns for every level but the first (the reference)."""
    if len(levels) < 2:
        return np.empty((len(s), 0))
    return np.column_stack([(s == v).astype(np.float64) for v in levels[1:]])


def controls(df, spell):
    """Control block. Spells (horizon, hazard): hour x date of the session end, result, pool,
    R, games in the session, log session minutes, net session rating change in the last
    game's pool. Unconditional: game-in-session, result, pool, R (as stop_hazard.py)."""
    g = np.minimum(df["game_in_session"].to_numpy(), G_CAP)
    score = df["score"].to_numpy()
    pool = df["pool"].to_numpy()
    blocks = [dummies(g, list(range(1, G_CAP + 1))),
              np.column_stack([(score == 0.5), (score == 0.0)]).astype(np.float64),
              dummies(pool, [p for p in POOLS if (pool == p).any()]),
              dummies(df["R"].to_numpy(), ROUNDS)]
    if spell:
        hr = df["hour"].to_numpy()
        blocks += [dummies(hr, sorted(np.unique(hr))),
                   np.column_stack([np.log1p(df["session_min"].to_numpy()),
                                    np.clip(df["net_change"].to_numpy(), -100, 100) / 100])]
    return np.hstack(blocks)


def demean(x, pid):
    """Subtract each player's mean from every column, in place (absorbs the player FE)."""
    n_p = pid.max() + 1
    cnt = np.maximum(np.bincount(pid, minlength=n_p), 1)
    cols = [x] if x.ndim == 1 else [x[:, k] for k in range(x.shape[1])]
    for c in cols:
        c -= (np.bincount(pid, weights=c, minlength=n_p) / cnt)[pid]
    return x


def fit_rd(df, y, spell):
    """RD at R with player FE and controls: tau, SE, N, players, mean of y below / above R.

    y is a numpy array aligned with df. The player FE is absorbed by demeaning; the
    controls are partialled out of y and the three RD terms (Frisch-Waugh), and the
    clustered OLS is run on the three residualised RD terms. Players with one
    observation are dropped first.
    """
    keep = df.select(pl.len().over("player_id") > 1).to_series().to_numpy()
    df, y = df.filter(pl.Series(keep)), y[keep].astype(np.float64)
    pid = df["player_id"].rank("dense").cast(pl.Int64).to_numpy() - 1
    d = df["d"].to_numpy().astype(np.float64)
    above = (d >= 0).astype(np.float64)
    out = dict(n=len(y), players=int(pid.max()) + 1,
               below=y[d < 0].mean(), above=y[d >= 0].mean())
    Z = demean(np.column_stack([y, above, d / BW, above * d / BW]), pid)
    X = demean(controls(df, spell), pid)
    Z -= X @ np.linalg.lstsq(X.T @ X, X.T @ Z, rcond=None)[0]
    del X
    r = sm.OLS(Z[:, 0], Z[:, 1:]).fit(cov_type="cluster", cov_kwds={"groups": pid})
    out.update(tau=r.params[0], se=r.bse[0])
    return out


def print_table(title, res):
    print(f"\n{title}")
    print(f"  {'':<34}{'N':>11}{'players':>10}{'below R':>9}{'above R':>9}"
          f"{'tau':>10}{'(SE)':>9}{'tau/below':>11}")
    for k, r in res.items():
        print(f"  {k:<34}{r['n']:>11,}{r['players']:>10,}{r['below']:>9.4f}{r['above']:>9.4f}"
              f"{r['tau']:>+10.4f}{'(' + format(r['se'], '.4f') + ')':>9}"
              f"{100 * r['tau'] / r['below']:>10.1f}%")


def style(ax):
    """The thesis plot style (plot_style.new_figure) for an axis made with plt.subplots."""
    ax.set_facecolor(plot_style.SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(plot_style.TEXT_MUTED)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=plot_style.TEXT_MUTED, labelsize=9)
    ax.grid(axis="y", color=plot_style.GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def plot_tau(res, labels, title, notes, xlabel, color, name):
    """One-panel figure: tau with a 95% CI for each entry of res."""
    fig, ax = plot_style.new_figure()
    fig.set_size_inches(8, 4.8)
    x = np.arange(len(res))
    tau = np.array([r["tau"] for r in res.values()])
    se = np.array([r["se"] for r in res.values()])
    ax.axhline(0, color=plot_style.TEXT_MUTED, linewidth=0.8)
    ax.errorbar(x, tau, yerr=1.96 * se, fmt="o", color=color, ms=5, capsize=3)
    ax.set_xticks(x, labels, rotation=30, ha="right")
    plot_style.add_titles(ax, title, notes, xlabel, "τ (change in probability), 95% CI")
    save(fig, name)


def save(fig, name, rect=None):
    """Save to figures/<script>/<name>_TAG.png (rect: the tight_layout area, to leave room on top)."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(rect=rect or (0, 0, 1, 1))
    out = FIG_DIR / f"{name}_{TAG}.png"
    fig.savefig(out, dpi=200, facecolor=plot_style.SURFACE)
    plt.close(fig)
    print(f"Wrote {out.relative_to(ROOT)}")
