"""
How often do players mix time controls within a session?

Lichess keeps a separate rating per pool (bullet, blitz, rapid, ...), and 10+0 is
rapid. If players often switch time controls mid-session, then a session's "last
game" is often not a 10+0 game, and the rating a player quits on may be in another
pool. This prints:
  1. the share of sessions that include more than one time control, and more than
     one rating pool
  2. for 10+0 games that are not the last game of their session, how often the
     next game is in a different time control / rating pool, and which ones

Sessions are built exactly as the thesis panel does (02_build_panel.py's
player_games + add_sessions, all time controls, all games before any removals).
Rating pool follows Lichess: estimated duration = base + 40 x increment seconds;
< 30 ultrabullet, < 180 bullet, < 480 blitz, < 1500 rapid, otherwise classical;
"-" is correspondence. Each figure is shown for all sessions and for sessions of
non-bot players (a bot account in any game of the session drops the session).

Input:  games/all_games_aug2026_dNN.parquet
Output: printed tables only

Usage:
  uv run "zz_FELLOWSHIP PROJECT/01_eda/time_control_mixing.py"
"""

import importlib.util
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parents[2]

# 02's settings, file paths and session code (its name starts with a digit, so it
# can't be imported the normal way).
_spec = importlib.util.spec_from_file_location(
    "build_panel", ROOT / "01_download_and_build" / "02_build_panel.py")
build_panel = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_panel)

DAYS = build_panel.DAYS
TC_10_0 = "600+0"
TOP_NEXT = 10  # how many next-game time controls to list


def rating_pool(tc):
    """Lichess rating pool from a 'base+inc' time-control string."""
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
    pg = build_panel.add_sessions(build_panel.player_games(build_panel.ALL_GAMES))
    pg = pg.with_columns(pool=rating_pool(pl.col("time_control")))
    return pg.with_columns(
        bot_session=pl.col("is_bot").any().over("session_id"),
        next_tc=pl.col("time_control").shift(-1).over("session_id"),
        next_pool=pl.col("pool").shift(-1).over("session_id"),
    )


def session_mixing(pg, label):
    s = pg.group_by("session_id").agg(
        n_games=pl.len(),
        n_tc=pl.col("time_control").n_unique(),
        n_pool=pl.col("pool").n_unique(),
        has_10_0=(pl.col("time_control") == TC_10_0).any(),
        last_is_10_0=pl.col("time_control").last() == TC_10_0,
    )
    print(f"\n{label}: share of sessions with more than one ...")
    print(f"  {'sessions':<34} {'n':>11}  {'time control':>12}  {'rating pool':>11}")
    for name, sub in [("all", s), ("with 2+ games", s.filter(pl.col("n_games") >= 2)),
                      ("with a 10+0 game", s.filter(pl.col("has_10_0"))),
                      ("with a 10+0 game and 2+ games",
                       s.filter(pl.col("has_10_0") & (pl.col("n_games") >= 2)))]:
        print(f"  {name:<34} {sub.height:>11,}  {(sub['n_tc'] > 1).mean():>12.1%}  "
              f"{(sub['n_pool'] > 1).mean():>11.1%}")
    w = s.filter(pl.col("has_10_0"))
    print(f"  Sessions with a 10+0 game whose last game is 10+0: {w['last_is_10_0'].mean():.1%}")


def after_10_0(pg, label):
    g = pg.filter(pl.col("time_control") == TC_10_0)
    nxt = g.filter(pl.col("next_tc").is_not_null())
    print(f"\n{label}: {g.height:,} 10+0 player-games; {1 - nxt.height / g.height:.1%} are the "
          f"last game of their session")
    print(f"  Of the {nxt.height:,} followed by another game in the session, the next game is")
    print(f"    a different time control: {(nxt['next_tc'] != TC_10_0).mean():.1%}")
    print(f"    a different rating pool (not rapid): {(nxt['next_pool'] != 'rapid').mean():.1%}")
    top = (nxt.group_by("next_tc", "next_pool").len().sort("len", descending=True)
           .head(TOP_NEXT).with_columns(share=pl.col("len") / nxt.height))
    print(f"  Most common next time controls:")
    for r in top.iter_rows(named=True):
        print(f"    {r['next_tc']:<8} {r['next_pool']:<12} {r['len']:>10,}  {r['share']:>6.1%}")


def main():
    print(f"Building sessions from {build_panel.ALL_GAMES.name} "
          f"(break > {build_panel.SESSION_GAP_MIN} min starts a new session) ...", flush=True)
    pg = player_games()
    humans = pg.filter(~pl.col("bot_session"))
    for df, label in [(pg, "All sessions"), (humans, "Non-bot sessions")]:
        session_mixing(df, label)
        after_10_0(df, label)


if __name__ == "__main__":
    main()
