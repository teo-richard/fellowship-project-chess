"""
Return hazard model: among players who stopped, is the hazard of coming back to play
lower or higher, at each length of time away, when the session ended just above a
round number R (600, 700, ..., 2500) rather than just below it?

Discrete-time hazard. Spell = time from the end of a session's last game to the start
of the player's next game (any pool; --event pool: the same pool). Time away is cut
at 10, 20, 30, 60, 90, 120 min, 6 h and 24 h (cuts at or below QUIT_GAP_MIN are
dropped): bins 10-20, 20-30, 30-60, 60-90, 90-120 min, 2-6 h, 6-24 h, 24 h+. Risk set
of bin k = spells still away, and still observed, at the start of the bin. A spell
censored inside bin k is left out of bin k (its outcome there is unknown). In the open
24 h+ bin, return = came back before the end of the data. Doc and results: return_hazard_by_bin.md. Shared method:
return_hazard_analysis.md. Shared sample and fit:
return_common.py.

Equation, one LPM per bin k (d = post-game rating of the last game - nearest R,
-BW <= d <= BW-1):
  return_ik = alpha_ik + tau_k * 1[d >= 0] + beta_1k * d + beta_2k * 1[d >= 0] * d
              + hour_x_date + result + pool + R + games_in_session
              + log(session minutes) + net session rating change + e_ik
Fitting each bin separately lets every coefficient, the player effect included, differ
by bin. alpha_ik absorbed by demeaning; controls partialled out (Frisch-Waugh); SEs
clustered by player. Conditions on stopping, like return_horizon.py.

Sample: return_common.py (the stop_hazard.py drops; R = 1500 left out).

Input:  the session file (00_sessions/sessions.py: d04, or June-August with PANEL_SAMPLE=daily)
Output: zz_FELLOWSHIP PROJECT/04_analysis_return_hazard/figures/return_hazard_by_bin/return_hazard_by_bin_TAG.png
        (tau_k with a 95% CI for each bin); TAG = dNN_gapGG_bwBB (+ _pool). Tables printed.

Usage:
  uv run "zz_FELLOWSHIP PROJECT/04_analysis_return_hazard/return_hazard_by_bin.py"   # main
  uv run "zz_FELLOWSHIP PROJECT/04_analysis_return_hazard/return_hazard_by_bin.py" --gap 30
"""

import numpy as np
import polars as pl

import return_common as rc
from return_common import plot_style

BINS = list(zip([rc.QUIT_GAP_MIN] + rc.CUTS, rc.CUTS + [np.inf]))  # (start, end] in minutes


def bin_label(a, b):
    if np.isinf(b):
        return f"{rc.fmt_min(a)}+"
    if a >= 120 and b >= 360:
        return f"{a / 60:g}–{b / 60:g} h"
    return f"{a:g}–{b:g} min"


def hazard(sb):
    """One RD per bin of time away, on the risk set of that bin."""
    res = {}
    for a, b in BINS:
        at = sb.filter((pl.col("G").is_null() | (pl.col("G") > a)) & (pl.col("C") > a))
        if np.isinf(b):
            s, y = at, at["G"].is_not_null().to_numpy()
        else:
            ev = (pl.col("G") <= b).fill_null(False)
            s = at.filter(ev | (pl.col("C") >= b))
            y = s.select(ev).to_series().to_numpy()
        res[bin_label(a, b)] = rc.fit_rd(s, y, spell=True)
    return res


def main():
    sb = rc.spells(rc.load((pl.col("stop") == 1) & rc.IN_BW))
    res = hazard(sb)
    rc.print_table("Hazard model: P(come back in the bin | away at its start), "
                   "conditional on stopping", res)
    rc.plot_tau(res, list(res),
                "Hazard of coming back, just above vs just below a round number",
                rc.SAMPLE_NOTE + [
                 "Jump at R in P(come back in the bin | still away at its start); one LPM per "
                 "bin with player FE and controls,",
                 "SEs clustered by player. Only players who stopped, so this describes the "
                 "stoppers (no causal claim)."],
                "Bin of time away", plot_style.SERIES, "return_hazard_by_bin")


if __name__ == "__main__":
    main()
