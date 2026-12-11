"""
Return unconditional model: does landing at or just above a round number R (600, 700,
..., 2500) change how long until the player's next game, without conditioning on
whether they stopped? And are the extra stops at R (stop_hazard.py's tau) short breaks
or the end of play?

Unit = every player-game in the bandwidth, stopped after or not. G = minutes from the
game's end to the start of the player's next game (any pool; --event pool: the same
pool). Outcome 1[G > t] for t = QUIT_GAP_MIN and each later cut (10, 20, 30, 60, 90,
120 min, 6 h, 24 h). A game whose G is unknown at t (no later game, and the data end
less than t after it) is left out at that t. tau_t / tau_10 = share of the extra
stoppers at R still away after t. Doc and results: return_unconditional.md. Shared method:
return_hazard_analysis.md. Shared sample and fit: return_common.py.

Equation (LPM; d = post-game rating - nearest R, -BW <= d <= BW-1):
  1[G > t]_ij = alpha_i + lambda_g(j) + tau_t * 1[d >= 0] + beta_1 * d
                + beta_2 * 1[d >= 0] * d + result + pool + R + e_ij
This is the right-hand side of stop_hazard.py. At t = QUIT_GAP_MIN (with --event any)
the outcome is `stop` and tau_t is stop_hazard.py's tau. alpha_i absorbed by
demeaning; controls partialled out (Frisch-Waugh); SEs clustered by player.

Sample: return_common.py (the stop_hazard.py drops; R = 1500 left out).

Input:  the session file (00_sessions/sessions.py: d04, or June-August with PANEL_SAMPLE=daily)
Output: zz_FELLOWSHIP PROJECT/04_analysis_return_hazard/figures/return_unconditional/return_unconditional_by_t_TAG.png
        (tau_t with a 95% CI for each t); TAG = dNN_gapGG_bwBB (+ _pool). Tables printed.

Usage:
  uv run "zz_FELLOWSHIP PROJECT/04_analysis_return_hazard/return_unconditional.py"   # main
  uv run "zz_FELLOWSHIP PROJECT/04_analysis_return_hazard/return_unconditional.py" --gap 30
"""

import polars as pl

import return_common as rc
from return_common import plot_style

THRESH = [rc.QUIT_GAP_MIN] + rc.CUTS


def unconditional(gb):
    """The jump at R in P(time to next game > t), for each t."""
    res = {}
    for t in THRESH:
        s = gb.filter(pl.col("G").is_not_null() | (pl.col("C") >= t))
        y = (s["G"] > t).fill_null(True).to_numpy()
        res[f"P(G > {rc.fmt_min(t)})"] = rc.fit_rd(s, y, spell=False)
    return res


def main():
    gb = rc.load().filter(rc.IN_BW)
    print(f"Player-games in the bandwidth d = −{rc.BW} … {rc.BW - 1}: {gb.height:,}")
    res = unconditional(gb)
    rc.print_table("Unconditional model: every game in the bandwidth, 1[time to next game > t]",
                   res)
    r0 = list(res.values())[0]
    print(f"\n  {'t':<34}{'tau_t / tau_first':>18}{'same ratio, below R':>21}")
    for k, r in res.items():
        print(f"  {k:<34}{r['tau'] / r0['tau']:>18.3f}{r['below'] / r0['below']:>21.3f}")
    rc.plot_tau(res, [rc.fmt_min(t) for t in THRESH],
                "Extra stops at a round number mostly last hours, not minutes",
                rc.SAMPLE_NOTE + [
                 "Jump at R in P(next game starts more than t later), every game near R "
                 "(stopped after or not); player FE,",
                 f"game-in-session, result, pool and R dummies; SEs clustered by player. "
                 f"At t = {rc.fmt_min(THRESH[0])} this is the stop hazard's τ."],
                "t", plot_style.SERIES_2, "return_unconditional_by_t")


if __name__ == "__main__":
    main()
