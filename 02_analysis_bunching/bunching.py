"""
Bunching: do players end sessions just above round ratings (600, 700, ..., 2500)?

If a round number is a reference point, more sessions should end with a rating
from R to R+W-1 than a smooth distribution would predict (W = --width, 15 by
default). Method and parameter
choices: bunching_analysis.md.

Sample: every rated game in every time control. A session ends when the player's
next game starts more than QUIT_GAP_MIN minutes after this one ends (sessions from
02_build_panel.py's player_games + add_sessions). Unit = a session's last game,
and its rating is the post-game rating in that game's own pool
(own_elo + white/black_rating_diff). Sessions are dropped if their last game is a
tournament/arena/swiss game, involves a bot, is correspondence, has no rating
change, or ends within QUIT_GAP_MIN of the end of the data.

Equation. Each rating is assigned to its nearest round number R (window R-50 to
R+49), d = rating - R. Counts n_d in 1-point bins, stacked over the R's, are fit by
OLS:
  n_d = sum_{k=0..P} beta_k (d/50)^k + sum_{j=0..14} gamma_j 1[d = j] + e_d,   d = -50..49
Counterfactual c_j = polynomial part at d = j. Excess mass B = sum_j gamma_j
(sessions); b = B / sum_{j=0..14} c_j (excess as a share of the counterfactual).
R = 1500 is left out: new accounts start at 1500, so 1450-1549 is never used.
SEs: Poisson bootstrap clustered by player (each player gets a Poisson(1) weight).
With --below V (V > 0), the bins just below R also get their own dummies:
  n_d = sum_k beta_k (d/50)^k + sum_{j=0..W-1} gamma_j 1[d = j]
        + sum_{j=-V..-1} delta_j 1[d = j] + e_d
so the polynomial is fitted only on the bins outside R-V ... R+W-1. Missing mass
M = sum_j delta_j (sessions); m = M / sum_{j=-V..-1} c_j; net = B + M.
Comparisons, same estimator:
  placebo   post-game rating after every game (final or not): should be b = 0 if
            ratings don't drift onto round numbers by themselves
  mirror    post-game rating after games that are NOT the last of their session:
            every game is one or the other, so extra stopping at R..R+14 must show
            up here as missing mass (b < 0)
  pre-game  rating before the session's last game: players who crossed R in that
            game sit just below R, so the mass moves to d < 0, not to d = 0..14

Input:  games/all_games_aug2026_dNN.parquet
Output (in zz_FELLOWSHIP PROJECT/02_analysis_bunching/figures/, suffix _dNN_gapGG_wWW;
with --below V > 0, in figures/belowV/ with suffix _dNN_gapGG_wWW_belowV):
  bunching_pooled            counts by d, counterfactual, bins of interest
  bunching_pooled_all        placebo: post-game rating after every game
  bunching_pooled_nonfinal   mirror: post-game rating after non-final games
  bunching_pooled_pre        pre-game rating of the last game
  bunching_by_round          b and 95% CI for each round number
  bunching_stacking          how the stacked histogram is built (n_d for 4 single R's, then summed)
  Tables are printed.

Usage:
  uv run "zz_FELLOWSHIP PROJECT/02_analysis_bunching/bunching.py"   # main: 10 min, R to R+14
  uv run "zz_FELLOWSHIP PROJECT/02_analysis_bunching/bunching.py" --gap 30 --width 10
  uv run "zz_FELLOWSHIP PROJECT/02_analysis_bunching/bunching.py" --below 15   # also R-15 to R-1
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

# 02's settings, file paths and session code (its name starts with a digit, so it
# can't be imported the normal way).
_spec = importlib.util.spec_from_file_location(
    "build_panel", ROOT / "01_download_and_build" / "02_build_panel.py")
build_panel = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_panel)

_args = argparse.ArgumentParser()
_args.add_argument("--gap", type=int, default=10,
                   help="a break longer than this (minutes) ends the session = quitting")
_args.add_argument("--width", type=int, default=15,
                   help="bins of interest are R ... R + width - 1")
_args.add_argument("--below", type=int, default=0,
                   help="also give the bins R - below ... R - 1 their own dummies (0 = off)")
ARGS = _args.parse_args()

QUIT_GAP_MIN = ARGS.gap
build_panel.SESSION_GAP_MIN = QUIT_GAP_MIN  # add_sessions reads this global

DAYS = build_panel.DAYS
DATES = "1 Aug 2026" if DAYS == 1 else f"1–{DAYS} Aug 2026"
INTEREST = ARGS.width  # bins of interest d = 0 ... INTEREST - 1
BELOW = ARGS.below  # bins just below R with their own dummy: d = -BELOW ... -1
TAG = f"d{DAYS:02d}_gap{QUIT_GAP_MIN}_w{INTEREST}" + (f"_below{BELOW}" if BELOW else "")
FIG_DIR = Path(__file__).resolve().parent / "figures"
if BELOW:  # keep the below-R version's figures apart, e.g. figures/below15/
    FIG_DIR = FIG_DIR / f"below{BELOW}"

ROUNDS = [r for r in range(600, 2501, 100) if r != 1500]  # 1500: new accounts start there
HALF = 50  # window R-50 ... R+49
D = np.arange(-HALF, HALF)  # distance to the round number, one 1-point bin each
ABOVE = (D >= 0) & (D < INTEREST)  # bins of interest
BELOW_BINS = (D >= -BELOW) & (D < 0)  # bins just below R (empty when BELOW = 0)
DEGREE = 3  # main polynomial degree
DEGREES = [1, 3, 5]  # sensitivity
N_BOOT = 500
SEED = 42
POOLS = ["ultrabullet", "bullet", "blitz", "rapid", "classical"]


def rating_pool(tc):
    """Lichess rating pool from a 'base+inc' time-control string (as in 01_eda/time_control_mixing.py)."""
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
    """Every player-game (all time controls) with sessions, pool and pre/post rating."""
    pg = build_panel.add_sessions(build_panel.player_games(build_panel.ALL_GAMES))
    diffs = pl.read_parquet(build_panel.ALL_GAMES,
                            columns=["game_id", "white_rating_diff", "black_rating_diff"])
    pg = pg.join(diffs, on="game_id", how="left").with_columns(
        rating_diff=pl.when(pl.col("color") == "white")
        .then(pl.col("white_rating_diff")).otherwise(pl.col("black_rating_diff")),
        pool=rating_pool(pl.col("time_control")),
        is_last=pl.col("game_in_session") == pl.col("session_n_games"),
        player_id=pl.col("player").rank("dense").cast(pl.Int64) - 1,
    )
    return pg.with_columns(post_elo=pl.col("own_elo") + pl.col("rating_diff"))


def drop_steps(df, label):
    """Apply the sample drops in order, printing how many rows each one removes."""
    cutoff = build_panel.DATA_END - timedelta(minutes=QUIT_GAP_MIN)
    steps = [
        ("tournament / arena / swiss game", pl.col("is_tournament")),
        ("a bot played", pl.col("is_bot") | pl.col("opp_is_bot")),
        ("correspondence", pl.col("pool") == "correspondence"),
        ("no rating change recorded", pl.col("rating_diff").is_null()),
    ]
    if label == "sessions":
        steps.append((f"ends within {QUIT_GAP_MIN} min of the end of the data",
                      pl.col("end_utc") > cutoff))
    print(f"\n{label}: {df.height:,}")
    for why, cond in steps:
        n = df.height
        df = df.filter(~cond.fill_null(False))
        print(f"  dropped {n - df.height:>10,}  {why}")
    print(f"  kept    {df.height:>10,}")
    return df


def cells(df, col):
    """Each row's histogram cell (pool, round number, d) and player, for rows inside a window."""
    r = ((pl.col(col) + HALF) // 100) * 100
    out = df.select(player_id="player_id", pool=pl.col("pool"), R=r, d=pl.col(col) - r).filter(
        pl.col("R").is_in(ROUNDS) & pl.col("pool").is_in(POOLS))
    pool_i = out["pool"].replace_strict({p: i for i, p in enumerate(POOLS)}).to_numpy()
    r_i = out["R"].replace_strict({r: i for i, r in enumerate(ROUNDS)}).to_numpy()
    d_i = out["d"].to_numpy() + HALF
    return (pool_i * len(ROUNDS) + r_i) * len(D) + d_i, out["player_id"].to_numpy()


def design(p):
    """Polynomial in d/50 of degree p, a dummy for each bin of interest, then one for
    each bin just below R (d = -BELOW ... -1)."""
    poly = np.column_stack([(D / HALF) ** k for k in range(p + 1)])
    dummies = np.column_stack([(D == j).astype(float)
                               for j in [*range(INTEREST), *range(-BELOW, 0)]])
    X = np.hstack([poly, dummies])
    assert np.linalg.matrix_rank(X) == X.shape[1]
    return X, p + 1


def fit_matrix(p):
    """Rows mapping counts n_d to B, the counterfactual summed over the bins of interest,
    M, and the counterfactual summed over the bins just below R (stacked, 4 x len(D)).

    OLS coefficients are linear in the counts, so all four are too, which makes the
    bootstrap a matrix product.
    """
    X, k = design(p)
    coef = np.linalg.pinv(X)  # (k + INTEREST + BELOW) x len(D)
    poly = X[:, :k] @ coef[:k]  # counts -> counterfactual in every bin
    return np.stack([coef[k:k + INTEREST].sum(axis=0), poly[ABOVE].sum(axis=0),
                     coef[k + INTEREST:].sum(axis=0), poly[BELOW_BINS].sum(axis=0)])


def ratios(B, cf, M, cf_below):
    """Columns B, b, M, m, net from the four sums (m = 0 when there is no below window)."""
    m = M / cf_below if BELOW else np.zeros_like(M)
    return np.column_stack([B, B / cf, M, m, B + M])


def estimate(counts, p=DEGREE):
    """Point estimate with statsmodels: B, b, counterfactual by bin, raw ratio."""
    X, k = design(p)
    res = sm.OLS(counts, X).fit()
    cf = X[:, :k] @ res.params[:k]
    below = (D >= -INTEREST) & (D < 0)  # raw-ratio denominator, same width as above
    B = res.params[k:k + INTEREST].sum()
    M = res.params[k + INTEREST:].sum()
    return dict(B=B, b=B / cf[ABOVE].sum(), M=M, m=M / cf[BELOW_BINS].sum() if BELOW else 0.0,
                net=B + M, cf=cf, n=counts.sum(),
                ratio=counts[ABOVE].sum() / counts[below].sum())


def histograms(idx, n_cells, weights=None):
    return np.bincount(idx, weights=weights, minlength=n_cells).reshape(
        len(POOLS), len(ROUNDS), len(D))


def bootstrap(samples, n_players):
    """Poisson bootstrap clustered by player: SEs of B, b, M, m, net for every sample
    and grouping."""
    rng = np.random.default_rng(SEED)
    rows = {p: fit_matrix(p) for p in DEGREES}
    n_cells = len(POOLS) * len(ROUNDS) * len(D)
    draws = {}
    for _ in range(N_BOOT):
        w = rng.poisson(1.0, n_players).astype(float)
        for name, (idx, pid) in samples.items():
            h = histograms(idx, n_cells, w[pid])
            groups = {"pooled": h.sum(axis=(0, 1))[None]}
            if name == "post":
                groups["round"] = h.sum(axis=0)
                groups["pool"] = h.sum(axis=1)
            for g, mat in groups.items():
                for p, fm in rows.items():
                    if g != "pooled" and p != DEGREE:
                        continue
                    draws.setdefault((name, g, p), []).append(ratios(*(mat @ fm.T).T))
    return {k: np.stack(v).std(axis=0) for k, v in draws.items()}  # (groups, [B, b, M, m, net])


def bin_colors():
    """Orange = bins of interest, green = bins just below R, blue = fitted bins."""
    return np.select([ABOVE, BELOW_BINS], [plot_style.SERIES_2, plot_style.SERIES_3],
                     plot_style.SERIES)


def plot_pooled(counts, est, se, title, name, unit):
    fig, ax = plot_style.new_figure()
    fig.set_size_inches(10, 4.5)
    ax.bar(D, counts, width=0.85, linewidth=0, color=bin_colors())
    ax.plot(D, est["cf"], color=plot_style.TEXT, linewidth=1.3,
            label=f"counterfactual (degree-{DEGREE} polynomial)")
    ax.axvspan(-0.5, INTEREST - 0.5, color=plot_style.SERIES_2, alpha=0.08, zorder=0)
    if BELOW:
        ax.axvspan(-BELOW - 0.5, -0.5, color=plot_style.SERIES_3, alpha=0.08, zorder=0)
    ax.axvline(-0.5, color=plot_style.TEXT_MUTED, linewidth=0.6, linestyle=":")
    ax.set_xlim(-HALF - 0.5, HALF - 0.5)
    span = counts.max() - counts.min()
    ax.set_ylim(max(0, counts.min() - span), counts.max() + 0.15 * span)
    ax.legend(frameon=False, fontsize=8.5, loc="lower left")
    notes = [f"{est['n']:,.0f} {unit}, all time controls, {DATES}; quitting = break > "
             f"{QUIT_GAP_MIN} min. Stacked over R = {ROUNDS[0]}–{ROUNDS[-1]} (no 1500).",
             f"Orange = bins of interest R to R+{INTEREST - 1}. Excess mass b = {est['b']:.3f} "
             f"(SE {se[1]:.3f}), B = {est['B']:,.0f} (SE {se[0]:,.0f}); player-clustered bootstrap.",
             "The y-axis does not start at zero."]
    if BELOW:
        notes[2:2] = [f"Green = bins just below R, R−{BELOW} to R−1, with their own dummies. "
                      f"Missing mass m = {est['m']:.3f} (SE {se[3]:.3f}), M = {est['M']:,.0f} "
                      f"(SE {se[2]:,.0f}).",
                      f"Net B + M = {est['net']:,.0f} (SE {se[4]:,.0f}). The counterfactual is "
                      f"fitted on the {len(D) - INTEREST - BELOW} blue bins only."]
    plot_style.add_titles(ax, title, notes, "Rating minus nearest round number R (d)",
                          f"Number of {unit.split(' ')[0]}")
    save(fig, name)


def plot_by_round(table):
    fig, ax = plot_style.new_figure()
    fig.set_size_inches(10, 4.5)
    ax.axhline(0, color=plot_style.TEXT_MUTED, linewidth=0.8)
    ax.errorbar(table["R"], table["b"], yerr=1.96 * table["se_b"], fmt="o",
                color=plot_style.SERIES, ecolor=plot_style.SERIES, elinewidth=1, capsize=2,
                label=f"b: excess at R to R+{INTEREST - 1}")
    if BELOW:
        ax.errorbar(table["R"] + 15, table["m"], yerr=1.96 * table["se_m"], fmt="s",
                    color=plot_style.SERIES_3, ecolor=plot_style.SERIES_3, elinewidth=1,
                    capsize=2, label=f"m: missing mass at R−{BELOW} to R−1")
        ax.legend(frameon=False, fontsize=8.5)
    ax.set_xticks(ROUNDS, [str(r) for r in ROUNDS], rotation=45)
    notes = [f"Session-ending post-game rating, all time controls, {DATES}; quitting = break > "
             f"{QUIT_GAP_MIN} min.",
             f"b = excess sessions at R to R+{INTEREST - 1} as a share of the counterfactual "
             f"(degree-{DEGREE} polynomial on R−{HALF} to R+{HALF - 1}); 95% CI, "
             "player-clustered bootstrap."]
    if BELOW:
        notes.append(f"Bins R−{BELOW} to R−1 have their own dummies; m = their missing mass as "
                     "a share of the counterfactual (shifted right for legibility).")
    plot_style.add_titles(ax, "Bunching just above each round number", notes,
                          "Round number R", "Excess mass b" + (" and m" if BELOW else ""))
    save(fig, "bunching_by_round")


def plot_stacking(post, examples=(900, 1300, 1700, 2100)):
    """How the stacked histogram is built: n_d in a few single windows, then the sum over R."""
    by_r = post.sum(axis=0)  # (rounds, d)
    fig = plt.figure(figsize=(11, 7.5), facecolor=plot_style.SURFACE)
    grid = fig.add_gridspec(2, len(examples), height_ratios=[1, 1.25], hspace=0.5, wspace=0.3)
    colors = bin_colors()

    def style(ax):
        ax.set_facecolor(plot_style.SURFACE)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(plot_style.TEXT_MUTED)
            ax.spines[side].set_linewidth(0.8)
        ax.tick_params(colors=plot_style.TEXT_MUTED, labelsize=8)
        ax.grid(axis="y", color=plot_style.GRID, linewidth=0.8)
        ax.set_axisbelow(True)

    for k, r in enumerate(examples):
        ax = fig.add_subplot(grid[0, k])
        style(ax)
        counts = by_r[ROUNDS.index(r)]
        ax.bar(r + D, counts, width=0.85, linewidth=0, color=colors)
        ax.axvline(r - 0.5, color=plot_style.TEXT_MUTED, linewidth=0.6, linestyle=":")
        ax.set_xticks([r - 50, r, r + 49], [str(r - 50), str(r), str(r + 49)])
        ax.set_title(f"R = {r}  ({counts.sum():,.0f} sessions)", loc="left", fontsize=9.5,
                     color=plot_style.TEXT, fontweight="bold")
        ax.set_xlabel("Post-game rating", color=plot_style.TEXT_MUTED, fontsize=8.5)
        if k == 0:
            ax.set_ylabel("n_d (sessions)", color=plot_style.TEXT_MUTED, fontsize=9)

    ax = fig.add_subplot(grid[1, :])
    style(ax)
    stacked = by_r.sum(axis=0)
    ax.bar(D, stacked, width=0.85, linewidth=0, color=colors)
    ax.axvline(-0.5, color=plot_style.TEXT_MUTED, linewidth=0.6, linestyle=":")
    ax.set_xlim(-HALF - 0.5, HALF - 0.5)
    ax.set_title(f"Stacked: n_d summed over all {len(ROUNDS)} round numbers "
                 f"({ROUNDS[0]}–{ROUNDS[-1]}, no 1500), {stacked.sum():,.0f} sessions",
                 loc="left", fontsize=9.5, color=plot_style.TEXT, fontweight="bold")
    ax.set_xlabel("Distance to the round number, d = rating − R", color=plot_style.TEXT_MUTED,
                  fontsize=9.5)
    ax.set_ylabel("n_d (sessions)", color=plot_style.TEXT_MUTED, fontsize=9)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:,.0f}"))

    fig.suptitle("Stacking the round numbers: each window is re-centred on R and the counts are "
                 "added up", x=0.06, ha="left", fontsize=12, fontweight="bold",
                 color=plot_style.TEXT)
    fig.text(0.06, 0.925,
             f"Session-ending post-game rating, all time controls, {DATES}; quitting = break > "
             f"{QUIT_GAP_MIN} min. Top: 4 of the {len(ROUNDS)} windows, in rating points. "
             f"Bottom: the sum of all {len(ROUNDS)}, by d.\n"
             f"Orange = bins of interest R to R+{INTEREST - 1}. "
             + (f"Green = bins R−{BELOW} to R−1. " if BELOW else "")
             + "Every y-axis starts at zero, so the bunching looks small next to the total.",
             fontsize=8.5, color=plot_style.TEXT_MUTED, va="top", linespacing=1.4)
    fig.subplots_adjust(top=0.84, bottom=0.08, left=0.07, right=0.98)
    out = FIG_DIR / f"bunching_stacking_{TAG}.png"
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=200, facecolor=plot_style.SURFACE)
    plt.close(fig)
    print(f"Wrote {out.relative_to(ROOT)}")


def save(fig, name):
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    out = FIG_DIR / f"{name}_{TAG}.png"
    fig.savefig(out, dpi=200, facecolor=plot_style.SURFACE)
    plt.close(fig)
    print(f"Wrote {out.relative_to(ROOT)}")


def main():
    print(f"Building sessions from {build_panel.ALL_GAMES.name} "
          f"(break > {QUIT_GAP_MIN} min ends a session) ...", flush=True)
    pg = player_games()
    n_players = pg["player_id"].max() + 1
    print(f"{pg.height:,} player-games, {pg['session_id'].n_unique():,} sessions, "
          f"{n_players:,} players")
    last = drop_steps(pg.filter(pl.col("is_last")), "sessions")
    nonfinal = drop_steps(pg.filter(~pl.col("is_last")), "non-final player-games")
    del pg

    samples = {"post": cells(last, "post_elo"), "all": cells(pl.concat([last, nonfinal]), "post_elo"),
               "nonfinal": cells(nonfinal, "post_elo"), "pre": cells(last, "own_elo")}
    n_cells = len(POOLS) * len(ROUNDS) * len(D)
    hists = {k: histograms(idx, n_cells) for k, (idx, _) in samples.items()}
    print(f"\nInside a window (R = {ROUNDS[0]}–{ROUNDS[-1]}, no 1500): "
          + ", ".join(f"{k} {h.sum():,}" for k, h in hists.items()))

    # cross-check with the EDA: 10+0 sessions, x00-x09 vs x90-x99
    s10 = last.filter(pl.col("time_control") == "600+0")["post_elo"].drop_nulls().to_numpy()
    s10 = s10[np.isin((s10 + HALF) // 100 * 100, ROUNDS)]
    dig = s10 % 100
    print(f"Cross-check, 10+0 sessions only: x00–x09 / x90–x99 = "
          f"{(dig < 10).sum() / (dig >= 90).sum():.3f} (EDA, panel sessions incl. 1500: 1.078)")

    print(f"\nBootstrapping ({N_BOOT} draws, Poisson weights by player) ...", flush=True)
    se = bootstrap(samples, n_players)

    def below_cols(est, s):
        """Extra columns M, m, net when the bins below R have dummies."""
        if not BELOW:
            return ""
        return (f" {est['M']:>9,.0f} {s[2]:>7,.0f} {est['m']:>7.3f} {s[3]:>6.3f}"
                f" {est['net']:>8,.0f} {s[4]:>7,.0f}")

    below_head = (f" {'M':>9} {'SE':>7} {'m':>7} {'SE':>6} {'net':>8} {'SE':>7}"
                  if BELOW else "")
    if BELOW:
        print(f"\nBins R−{BELOW} to R−1 have their own dummies: polynomial fitted on "
              f"{len(D) - INTEREST - BELOW} bins. M = missing mass below R, m = M / counterfactual "
              "there, net = B + M.")
    print(f"\nPooled over round numbers (degree {DEGREE}); "
          f"raw = (R to R+{INTEREST - 1}) / (R−{INTEREST} to R−1)")
    print(f"  {'sample':<42} {'n':>11} {'B':>9} {'SE':>7} {'b':>7} {'SE':>6} {'raw':>6}"
          + below_head)
    labels = {"post": "Post-game rating, last game (main)",
              "all": "Placebo: post-game rating, every game",
              "nonfinal": "Mirror: post-game rating, non-final games",
              "pre": "Pre-game rating, last game"}
    pooled = {}
    for k, h in hists.items():
        est = pooled[k] = estimate(h.sum(axis=(0, 1)))
        s = se[(k, "pooled", DEGREE)][0]
        print(f"  {labels[k]:<42} {est['n']:>11,.0f} {est['B']:>9,.0f} {s[0]:>7,.0f} "
              f"{est['b']:>7.3f} {s[1]:>6.3f} {est['ratio']:>6.3f}" + below_cols(est, s))

    print("\nSensitivity to the polynomial degree (pooled, b with SE"
          + (", then m with SE)" if BELOW else ")"))
    for k in hists:
        cols = []
        for p in DEGREES:
            e, s = estimate(hists[k].sum(axis=(0, 1)), p), se[(k, "pooled", p)][0]
            cols.append(f"p={p}: {e['b']:.3f} ({s[1]:.3f})"
                        + (f" {e['m']:.3f} ({s[3]:.3f})" if BELOW else ""))
        print(f"  {labels[k]:<42} " + "   ".join(cols))

    post = hists["post"]
    print(f"\nBy round number (session-ending post-game rating, degree {DEGREE})")
    print(f"  {'R':>5} {'n':>9} {'B':>8} {'SE':>6} {'b':>7} {'SE':>6} {'raw':>6}" + below_head)
    rows = []
    for i, r in enumerate(ROUNDS):
        est, s = estimate(post[:, i].sum(axis=0)), se[("post", "round", DEGREE)][i]
        rows.append(dict(R=r, b=est["b"], se_b=s[1], m=est["m"], se_m=s[3]))
        print(f"  {r:>5} {est['n']:>9,.0f} {est['B']:>8,.0f} {s[0]:>6,.0f} {est['b']:>7.3f} "
              f"{s[1]:>6.3f} {est['ratio']:>6.3f}" + below_cols(est, s))

    print(f"\nBy rating pool (session-ending post-game rating, degree {DEGREE})")
    print(f"  {'pool':<12} {'n':>9} {'B':>8} {'SE':>6} {'b':>7} {'SE':>6} {'raw':>6}" + below_head)
    for i, pool in enumerate(POOLS):
        counts = post[i].sum(axis=0)
        if counts.sum() < 10_000:
            print(f"  {pool:<12} {counts.sum():>9,} (too few to fit)")
            continue
        est, s = estimate(counts), se[("post", "pool", DEGREE)][i]
        print(f"  {pool:<12} {est['n']:>9,.0f} {est['B']:>8,.0f} {s[0]:>6,.0f} {est['b']:>7.3f} "
              f"{s[1]:>6.3f} {est['ratio']:>6.3f}" + below_cols(est, s))

    print()
    plot_pooled(hists["post"].sum(axis=(0, 1)), pooled["post"], se[("post", "pooled", DEGREE)][0],
                "Session-ending ratings bunch just above round numbers", "bunching_pooled",
                "sessions (last game)")
    plot_pooled(hists["all"].sum(axis=(0, 1)), pooled["all"], se[("all", "pooled", DEGREE)][0],
                "Placebo: ratings after every game do not bunch", "bunching_pooled_all",
                "player-games (every game)")
    plot_pooled(hists["nonfinal"].sum(axis=(0, 1)), pooled["nonfinal"],
                se[("nonfinal", "pooled", DEGREE)][0],
                "Mirror: fewer players continue from just above a round number",
                "bunching_pooled_nonfinal", "non-final player-games")
    plot_pooled(hists["pre"].sum(axis=(0, 1)), pooled["pre"], se[("pre", "pooled", DEGREE)][0],
                "Pre-game rating in the session's last game", "bunching_pooled_pre",
                "sessions (last game)")
    plot_by_round(pl.DataFrame(rows))
    plot_stacking(hists["post"])


if __name__ == "__main__":
    main()
