"""
Shared code for the three return models in this folder (not a model itself):
  return_horizon.py        back within 1 / 6 / 24 h, and minutes away capped at 24 h
  return_hazard_by_bin.py  discrete-time hazard of coming back, one LPM per bin of time away
  return_unconditional.py  every game, 1[next game starts > t later]: no conditioning on stopping

What is here: the command-line options (all three scripts take the same ones), the
sample (sessions, drops, time to the next game, window around R), the RD fit with
player FE, and printing / plot helpers. The sample is read one chunk of players at a time
and the fits never build the full matrix of dummies, so June-August fits in memory. Shared method: return_hazard_analysis.md;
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

Input: the session file (00_sessions/sessions.py: d04, or June-August with PANEL_SAMPLE=daily)
"""

import argparse
import importlib.util
import sys
from datetime import timedelta
from pathlib import Path

import numpy as np
import polars as pl

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "02_eda"))
import plot_style  # noqa: E402
from plot_style import plt  # noqa: E402,F401  (re-exported for the scripts)

_spec = importlib.util.spec_from_file_location(
    "build_panel", ROOT / "01_download_and_build" / "02_build_panel.py")
build_panel = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_panel)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "00_sessions"))
import sessions  # noqa: E402  (the session file: every player-game with its session)

_args = argparse.ArgumentParser()
_args.add_argument("--gap", type=int, default=10,
                   help="a break longer than this (minutes) ends the session = stopping")
_args.add_argument("--bw", type=int, default=15, help="bandwidth: keep -bw <= d <= bw-1")
_args.add_argument("--event", choices=["any", "pool"], default="any",
                   help="event = next game in any pool, or next game in the same pool")
ARGS = _args.parse_args()

QUIT_GAP_MIN = ARGS.gap
BW = ARGS.bw
EVENT = ARGS.event
DAYS = build_panel.DAYS
DATES = sessions.DATES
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


KEEP = ["player_id", "game_in_session", "score", "pool", "R", "d", "stop", "G", "C", "hour",
        "session_min", "net_change"]  # all the models and figures use


def player_games(part):
    """One part of the session file (a chunk of players, every game of theirs) with pool,
    post-game rating, stop, and time to the next game.

    G = minutes from the game's end to the start of the player's next game (any pool, or
    the same pool with --event pool); null if there is none in the data. C = minutes
    from the game's end to the end of the data (the longest G we could see).
    """
    pg = pl.read_parquet(part, columns=[
        "player_id", "session_id", "game_in_session", "session_n_games", "start_utc", "end_utc",
        "session_start", "pool", "score", "own_elo", "rating_diff", "is_tournament", "is_bot",
        "opp_is_bot"])
    # a part is sorted by player and start time; window shifts follow that order
    nxt = (pl.col("start_utc").shift(-1).over(["player_id", "pool"]) if EVENT == "pool"
           else pl.col("start_utc").shift(-1).over("player_id"))
    pg = pg.with_columns(
        stop=(pl.col("game_in_session") == pl.col("session_n_games")).cast(pl.Int8),
        net_change=pl.col("rating_diff").fill_null(0).sum().over(["session_id", "pool"]),
        G=(nxt - pl.col("end_utc")).dt.total_seconds() / 60,
        C=(pl.lit(build_panel.DATA_END) - pl.col("end_utc")).dt.total_seconds() / 60,
        hour=((pl.col("end_utc") - pl.lit(build_panel.DATA_START)).dt.total_seconds() // 3600)
        .cast(pl.Int32),
        post_elo=pl.col("own_elo") + pl.col("rating_diff"),
        session_min=(pl.col("end_utc") - pl.col("session_start")).dt.total_seconds() / 60,
    )
    return pg.drop("start_utc", "session_id", "session_n_games", "own_elo")


def drop_steps():
    """The sample drops of stop_hazard.py, in order: [(why, condition to drop), ...]."""
    gap = timedelta(minutes=QUIT_GAP_MIN)
    return [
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


def add_window(df):
    """Nearest round number R and distance d of the post-game rating; keep R in ROUNDS."""
    r = ((pl.col("post_elo") + HALF) // 100) * 100
    return df.with_columns(R=r, d=(pl.col("post_elo") - r).cast(pl.Int64)).filter(
        pl.col("R").is_in(ROUNDS) & pl.col("pool").is_in(POOLS))


def load(where=None):
    """Every kept player-game whose post-game rating is in a window around some R; with
    where (a polars condition), only those of them, e.g. IN_BW or the session ends.

    Read one part of the session file at a time (a chunk of players): the time to the next
    game and the session's rating change need every game of a player, but never the games
    of two chunks together. Only the rows and columns the models use are kept, so the
    whole history is never in memory. The drops are counted over all parts, in order."""
    print(f"Building sessions from {sessions.SOURCE} (break > {QUIT_GAP_MIN} min "
          f"ends a session; event = next game in {EVENT} pool) ...", flush=True)
    steps = drop_steps()
    n_all, dropped, n_window, kept = 0, [0] * len(steps), 0, []
    for part in sessions.parts(QUIT_GAP_MIN):
        df = player_games(part)
        n_all += df.height
        for i, (_, cond) in enumerate(steps):
            n = df.height
            df = df.filter(~cond.fill_null(False))
            dropped[i] += n - df.height
        df = add_window(df)
        n_window += df.height
        kept.append((df if where is None else df.filter(where)).select(KEEP))
        del df
    print(f"\nplayer-games: {n_all:,}")
    for (why, _), n in zip(steps, dropped):
        print(f"  dropped {n:>11,}  {why}")
    print(f"  kept    {n_all - sum(dropped):>11,}")
    print(f"In a window (R = {ROUNDS[0]}–{ROUNDS[-1]}, no 1500): {n_window:,} player-games")
    return pl.concat(kept)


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


def demean(x, pid):
    """Subtract each player's mean from every column, in place (absorbs the player FE)."""
    n_p = pid.max() + 1
    cnt = np.maximum(np.bincount(pid, minlength=n_p), 1)
    cols = [x] if x.ndim == 1 else [x[:, k] for k in range(x.shape[1])]
    for c in cols:
        c -= (np.bincount(pid, weights=c, minlength=n_p) / cnt)[pid]
    return x


def codes(s):
    """Dense integer codes 0 ... L-1 of a polars column's values."""
    return s.rank("dense").cast(pl.Int32).to_numpy() - 1


def cluster_ols(y, X, pid):
    """OLS of y on X (no constant) with player-clustered SEs and statsmodels' small-sample
    factor G/(G-1) x (N-1)/(N-K), K = X's columns. Returns coefficients and covariance."""
    n, k = X.shape
    XtX = X.T @ X
    beta = np.linalg.solve(XtX, X.T @ y)
    u = y - X @ beta
    n_c = pid.max() + 1
    S = np.column_stack([np.bincount(pid, weights=X[:, j] * u, minlength=n_c) for j in range(k)])
    bread = np.linalg.inv(XtX)
    return beta, bread @ (S.T @ S) @ bread * (n_c / (n_c - 1)) * ((n - 1) / (n - k))


def fit_rd(df, y, spell, chunk=500_000):
    """RD at R with player FE and controls: tau, SE, N, players, mean of y below / above R.

    y is a numpy array aligned with df. Players with one observation are dropped first.
    The controls and the player FE are partialled out of y and the three RD terms
    (Frisch-Waugh), and the SEs are clustered by player with the small-sample factor
    counting the three RD terms. Controls: game-in-session, result, pool and R dummies (as
    stop_hazard.py); with spell=True (horizon, hazard) also hour x date of the session
    end, log session minutes and the net session rating change in the last game's pool.

    The matrix of dummies is never built whole (hour x date alone is up to 24 x days
    columns). The player FE is absorbed by demeaning, and the cross-products X'X are added
    up a block of rows at a time. The hour x date dummies never become columns: their
    cross-products with the other regressors are sums within each hour, and with each
    other they are the hour counts minus the players' hour-by-hour counts (a sparse
    matrix). The result is the same least-squares fit as with every dummy as a column.
    """
    keep = df.select(pl.len().over("player_id") > 1).to_series().to_numpy()
    df, y = df.filter(pl.Series(keep)), y[keep].astype(np.float64)
    n = len(y)
    pid = codes(df["player_id"])
    n_p = int(pid.max()) + 1
    d = df["d"].to_numpy().astype(np.float64)
    above = (d >= 0).astype(np.float64)
    out = dict(n=n, players=n_p, below=y[d < 0].mean(), above=y[d >= 0].mean())
    g = np.minimum(df["game_in_session"].to_numpy(), G_CAP).astype(np.int8)
    score = df["score"].to_numpy()
    cats = [g, codes(df["pool"]), codes(df["R"])]
    levels = [np.unique(a)[1:] for a in cats]  # every level but the first
    cont = ([np.log1p(df["session_min"].to_numpy()),
             np.clip(df["net_change"].to_numpy(), -100, 100) / 100] if spell else [])
    hour = codes(df["hour"]) if spell else None
    del df

    def block(sl):
        """y, the three RD terms and the controls that are columns, for a slice of rows."""
        a, dd = above[sl], d[sl] / BW
        cols = [y[sl], a, dd, a * dd, score[sl] == 0.5, score[sl] == 0.0]  # result: ref win
        cols += [c[sl] for c in cont]
        for arr, lev in zip(cats, levels):
            cols += [arr[sl] == v for v in lev]
        return np.column_stack(cols).astype(np.float64)

    k = 6 + len(cont) + sum(len(lev) for lev in levels)  # y, 3 RD terms, k - 4 controls
    n_h = int(hour.max()) + 1 if spell else 0
    cnt = np.bincount(pid, minlength=n_p).astype(np.float64)
    sls = [slice(a, min(a + chunk, n)) for a in range(0, n, chunk)]
    M = np.zeros((n_p, k))  # player means
    for sl in sls:
        X = block(sl)
        for j in range(k):
            M[:, j] += np.bincount(pid[sl], weights=X[:, j], minlength=n_p)
    M /= cnt[:, None]
    G = np.zeros((k + n_h, k + n_h))  # cross-products of [y, RD, controls, hour dummies]
    for sl in sls:
        X = block(sl) - M[pid[sl]]
        G[:k, :k] += X.T @ X
        for j in range(k if spell else 0):
            G[k:, j] += np.bincount(hour[sl], weights=X[:, j], minlength=n_h)
    if spell:
        from scipy import sparse
        G[:k, k:] = G[k:, :k].T
        C = sparse.csr_matrix((np.ones(n), (pid, hour)), shape=(n_p, n_h))  # games per player-hour
        C = sparse.diags(1 / np.sqrt(cnt)) @ C
        G[k:, k:] = np.diag(np.bincount(hour, minlength=n_h)) - (C.T @ C).toarray()
        del C
    # controls (columns 4 ... and the hours) out of y and the RD terms; lstsq: the hour
    # dummies add up to the constant, which the player FE has already absorbed
    B = np.linalg.lstsq(G[4:, 4:], G[4:, :4], rcond=None)[0]
    Z = np.empty((n, 4))
    for sl in sls:
        X = block(sl) - M[pid[sl]]
        Z[sl] = X[:, :4] - X[:, 4:] @ B[:k - 4]
    del M
    if spell:
        Z -= demean(B[k - 4:][hour], pid)
    beta, V = cluster_ols(Z[:, 0], Z[:, 1:], pid)
    out.update(tau=beta[0], se=np.sqrt(V[0, 0]))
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
