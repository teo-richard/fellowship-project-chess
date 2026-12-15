"""
The session file: every player-game of every time control, with its session, rating pool
and rating change, built once and read by every analysis in this project.

Question: none (data step). Each analysis used to rebuild every player's whole history in
memory (02_build_panel.py's player_games + add_sessions on all games). That takes about
5 GB for d04 and would take about 120 GB for June-August, once per script. This step does
it once, one chunk of players at a time, and saves only the columns the analyses use.

Unit: one row per player per game, all time controls, sorted by player, start time and
game within each part. Sessions are 02_build_panel.py's: a break longer than --gap minutes
between the end of one game and the start of the player's next game starts a new session.
Nothing is dropped here; each analysis applies its own sample drops.

Columns:
  player_id        0, 1, 2, ... (labels only: numbered within a chunk, continued across chunks)
  session_id       unique across the file (continued across chunks)
  game_in_session, session_n_games
  start_utc, end_utc, session_start, session_end (first start and last end in the session)
  time_control     'base+inc' in seconds ('-' = correspondence)
  pool             Lichess rating pool of the time control (rating_pool below)
  score            1 / 0.5 / 0, empty if the game has no result
  own_elo          rating before the game
  rating_diff      the player's rating change in the game (post-game rating = own_elo + rating_diff)
  is_tournament, is_bot, opp_is_bot

Chunks: the players are split as in 02 (hash of the lowercased name, PANEL_CHUNKS: 1 for
d04, 16 for the daily files), so all of a player's games are in one chunk. Each chunk is
written to its own part file, so a run that stops is continued by running it again:
finished parts are kept. With one chunk (d04) the file equals what the scripts built
before, labels included.

Input:  games/ (ALL_GAMES of 01_download_and_build/02_build_panel.py: d04, or the daily
        files with PANEL_SAMPLE=daily, optionally PANEL_START / PANEL_END)
Output: zz_FELLOWSHIP PROJECT/00_sessions/data/sessions_<DATA_TAG>_gap<G>/part_*.parquet
        (+ done.json when every part is written)
Usage:  uv run "zz_FELLOWSHIP PROJECT/00_sessions/sessions.py" [--gap 10 30 60]
        The analyses call load(), which builds a missing file first, so running this by
        hand is only needed to build ahead (as on the server).
"""

import argparse
import atexit
import importlib.util
import json
import time
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parents[2]
# 02's settings, paths and session code (its name starts with a digit, so it can't be
# imported the normal way).
_spec = importlib.util.spec_from_file_location(
    "build_panel", ROOT / "01_download_and_build" / "02_build_panel.py")
build_panel = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_panel)

DATA_DIR = Path(__file__).resolve().parent / "data"
DAYS = build_panel.DAYS
DATA_TAG = build_panel.DATA_TAG
COLUMNS = ["player_id", "session_id", "game_in_session", "session_n_games", "start_utc", "end_utc",
           "session_start", "session_end", "time_control", "pool", "score", "own_elo",
           "rating_diff", "is_tournament", "is_bot", "opp_is_bot"]

if build_panel.PANEL_SAMPLE == "d04":
    DATES = "1 Aug 2026" if DAYS == 1 else f"1–{DAYS} Aug 2026"  # for figure notes
    SOURCE = build_panel.ALL_GAMES.name  # for the scripts' progress lines
else:
    _a, _b = build_panel.DAILY_START, build_panel.DAILY_END
    DATES = f"{_a.day} {_a:%b} – {_b.day} {_b:%b %Y}"
    SOURCE = f"the daily files {DATA_TAG}"

# Every script that imports this module prints its run time and peak memory when it ends
# (also after an error), so a test on the server shows what a larger run would need.
_T0 = time.time()
atexit.register(lambda: print(f"Run took {time.time() - _T0:.0f} s; peak memory "
                              f"{build_panel.peak_memory_gb():.1f} GB", flush=True))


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


def folder(gap):
    return DATA_DIR / f"sessions_{DATA_TAG}_gap{gap}"


def build(gap):
    """Write the session file for this session break (minutes), chunk by chunk."""
    out, chunks = folder(gap), build_panel.PANEL_CHUNKS
    if build_panel.PANEL_SAMPLE != "d04":
        build_panel.check_daily_inputs()
    out.mkdir(parents=True, exist_ok=True)
    build_panel.SESSION_GAP_MIN = gap  # add_sessions reads this global
    print(f"Session file {out.name}: {chunks} chunk(s) of players from {SOURCE}", flush=True)
    t0, rows, next_player, next_session = time.time(), 0, 0, 0
    for k in range(chunks):
        part = out / f"part_{k:03d}_of_{chunks:03d}.parquet"
        if not part.exists():
            pg = build_panel.add_sessions(build_panel.player_games(
                build_panel.ALL_GAMES, chunk=(k, chunks) if chunks > 1 else None, extra=True))
            pg = pg.with_columns(
                player_id=pl.col("player").rank("dense").cast(pl.Int64) - 1 + next_player,
                session_id=pl.col("session_id") + next_session,
                pool=rating_pool(pl.col("time_control")),
                session_start=pl.col("start_utc").min().over("session_id"),
                session_end=pl.col("end_utc").max().over("session_id"),
            ).select(COLUMNS)
            tmp = part.with_suffix(".tmp")  # renamed when complete, so a part is never half-written
            pg.write_parquet(tmp)
            del pg
            tmp.replace(part)
        ids = pl.scan_parquet(part).select(
            n=pl.len(), player=pl.col("player_id").max(), session=pl.col("session_id").max()).collect()
        rows += ids["n"][0]
        if ids["n"][0]:
            next_player, next_session = ids["player"][0] + 1, ids["session"][0]
        print(f"  part {k + 1}/{chunks}: {rows:,} player-games so far ({time.time() - t0:.0f} s, "
              f"peak memory {build_panel.peak_memory_gb():.1f} GB)", flush=True)
    (out / "done.json").write_text(json.dumps(
        {"player_games": rows, "players": next_player, "sessions": next_session, "chunks": chunks}))
    print(f"  {rows:,} player-games, {next_player:,} players, {next_session:,} sessions")


def scan(gap, columns=COLUMNS):
    """These columns of the session file for this break, not read yet (a LazyFrame);
    builds the file first if needed. Filter and select before collecting, so that only
    the rows and columns an analysis keeps are ever in memory."""
    if not (folder(gap) / "done.json").exists():
        build(gap)
    return pl.scan_parquet(sorted(folder(gap).glob("part_*.parquet"))).select(columns)


def parts(gap):
    """The session file's part files, in order (built first if needed). Each part holds
    every game of one chunk of players, sorted by player and start time, so anything
    computed within a player or a session can be done one part at a time."""
    scan(gap)
    return sorted(folder(gap).glob("part_*.parquet"))


def load(gap, columns=COLUMNS):
    """These columns of the session file for this break, every row, in memory."""
    return scan(gap, columns).collect()


def totals(gap):
    """The file's counts: {"player_games", "players", "sessions", "chunks"}."""
    scan(gap)
    return json.loads((folder(gap) / "done.json").read_text())


def drop_lazy(lf, steps, label="player-games", width=11):
    """Apply sample drops in order to a LazyFrame without reading it into memory.

    steps = [(why, condition to drop), ...]. Prints how many rows each step removes
    (rows already dropped by an earlier step aren't counted again), from one pass over
    the file. Returns the filtered LazyFrame and the number of rows kept."""
    alive, aggs = pl.lit(True), [pl.len().alias("n")]
    for i, (_, cond) in enumerate(steps):
        c = cond.fill_null(False)
        aggs.append((alive & c).sum().alias(f"s{i}"))
        alive = alive & ~c
    counts = lf.select(aggs).collect(engine="streaming").row(0)
    print(f"\n{label}: {counts[0]:,}")
    for (why, _), n in zip(steps, counts[1:]):
        print(f"  dropped {n:>{width},}  {why}")
    kept = counts[0] - sum(counts[1:])
    print(f"  kept    {kept:>{width},}")
    return lf.filter(alive), kept


if __name__ == "__main__":
    _args = argparse.ArgumentParser()
    _args.add_argument("--gap", type=int, nargs="+", default=[10],
                       help="session break(s) in minutes; one file each")
    for _gap in _args.parse_args().gap:
        build(_gap)
