"""A grading batch: select games, evaluate each distinct position once, write each game's grades.

The work unit is a position, not a game, so one long game can't hold up the batch. Positions
are queued game by game and the engines take them FIFO, so earlier games finish, and are
written, first. A crash keeps every game already written; a re-run skips them.

Each game's grading is traced to the grader project before its grades are written, so the
grades can name the run they came from. A trace LangSmith doesn't take is reported, and the
grades go out without a source run rather than not at all.
"""

import asyncio
import time
import uuid
from collections.abc import Callable, Iterable, Sequence
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Literal, Protocol

from langchain_chess.engine import Grader
from langchain_chess.grading import Analysis, GameGrade, engine_fens, grade_game
from langchain_chess_cli.grade.records import Feedback, GameRecord, RootRun, feedback, game_record
from langchain_chess_cli.grade.store import ProjectQuery
from langchain_chess_cli.grade.trace import GRADER_PROJECT, grader_trace

if TYPE_CHECKING:
    from langsmith.run_trees import RunTree


class Store(Protocol):
    async def find_threads(self, query: ProjectQuery) -> list[str]: ...
    async def thread_runs(self, project: str, thread_id: str) -> list[RootRun]: ...
    def graded(self, run_id: str) -> str | None: ...
    def trace(self, root: "RunTree") -> None: ...
    def replace(self, runs: Sequence[RootRun], entries: Sequence[Feedback]) -> None: ...


class Evaluator(Protocol):
    @property
    def grader(self) -> Grader: ...
    async def analyse(self, fen: str) -> Analysis: ...


type Pools = Callable[[int], AbstractAsyncContextManager[Evaluator]]
"""Opens a pool of that many engines."""


@dataclass(frozen=True, slots=True)
class Threads:
    project: str
    ids: tuple[str, ...]


type Selection = Threads | ProjectQuery


@dataclass(frozen=True, slots=True)
class Skipped:
    thread_id: str
    reason: Literal["no_game", "graded"]


@dataclass(frozen=True, slots=True)
class Planned:
    grader: Grader
    games: tuple[GameRecord, ...]
    positions: int
    workers: int
    dry_run: bool
    grader_project: str = GRADER_PROJECT


@dataclass(frozen=True, slots=True)
class Untraced:
    """The game's grader trace didn't go through; its grades go out without a source run."""

    thread_id: str
    reason: str


@dataclass(frozen=True, slots=True)
class Graded:
    record: GameRecord
    grade: GameGrade
    positions_done: int
    positions_total: int
    elapsed_s: float
    trace_id: str | None = None
    """The root of the game's grader trace; None when it couldn't be traced."""


type Event = Skipped | Planned | Untraced | Graded


@dataclass(frozen=True, slots=True)
class Summary:
    graded: int
    skipped: int
    positions: int


async def _bounded[T](limit: int, calls: Iterable[Callable[[], T]]) -> list[T]:
    semaphore = asyncio.Semaphore(limit)

    async def one(call: Callable[[], T]) -> T:
        async with semaphore:
            return await asyncio.to_thread(call)

    return await asyncio.gather(*(one(c) for c in calls))


async def grade_batch(
    selection: Selection,
    store: Store,
    pools: Pools,
    *,
    workers: int,
    force: bool = False,
    dry_run: bool = False,
    concurrency: int = 8,
    grader_project: str = GRADER_PROJECT,
    report: Callable[[Event], None] = lambda _: None,
    clock: Callable[[], float] = time.monotonic,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> Summary:
    if isinstance(selection, Threads):
        project, ids = selection.project, list(dict.fromkeys(selection.ids))
    else:
        project, ids = selection.project, await store.find_threads(selection)

    semaphore = asyncio.Semaphore(concurrency)

    async def thread_runs(thread_id: str) -> list[RootRun]:
        async with semaphore:
            return await store.thread_runs(project, thread_id)

    runs = await asyncio.gather(*(thread_runs(t) for t in ids))
    records: list[GameRecord] = []
    skipped = 0
    for thread_id, thread in zip(ids, runs, strict=True):
        record = game_record(thread_id, thread)
        if record is None:
            skipped += 1
            report(Skipped(thread_id, "no_game"))
        else:
            records.append(record)
    if not records:
        return Summary(graded=0, skipped=skipped, positions=0)

    async with pools(1) as probe:
        grader = probe.grader
    if not force:
        marks = await _bounded(
            concurrency, [lambda r=r: store.graded(r.last_run.id) for r in records]
        )
        todo = []
        for record, mark in zip(records, marks, strict=True):
            if mark == grader.fingerprint:
                skipped += 1
                report(Skipped(record.thread_id, "graded"))
            else:
                todo.append(record)
        records = todo

    fens = engine_fens(r.positions for r in records)
    size = max(1, min(workers, len(fens)))
    report(Planned(grader, tuple(records), len(fens), size, dry_run, grader_project))
    if dry_run or not records:
        return Summary(graded=0, skipped=skipped, positions=0)

    async with pools(size) as pool:
        done = 0
        started, began = clock(), now()
        analysed: dict[str, datetime] = {}

        async def evaluate(fen: str) -> Analysis:
            nonlocal done
            analysis = await pool.analyse(fen)
            done += 1
            analysed[fen] = now()
            return analysis

        tasks = {fen: asyncio.ensure_future(evaluate(fen)) for fen in fens}

        async def finish(record: GameRecord) -> None:
            unsettled = [p.fen for p in record.positions if p.settled is None]
            analyses = dict(
                zip(unsettled, await asyncio.gather(*(tasks[f] for f in unsettled)), strict=True)
            )
            grade = grade_game(record.positions, record.moves, analyses)
            generation = uuid.uuid4().hex
            trace: RunTree | None = grader_trace(
                record,
                grade,
                grader,
                project=grader_project,
                generation=generation,
                began=began,
                ended=now(),
                analysed=analysed,
            )
            try:
                await asyncio.to_thread(store.trace, trace)
            except Exception as error:
                report(Untraced(record.thread_id, f"{type(error).__name__}: {error}"))
                trace = None
            entries = feedback(record, grade, grader, generation, trace=trace)
            await asyncio.to_thread(store.replace, record.runs, entries)
            trace_id = None if trace is None else str(trace.id)
            report(Graded(record, grade, done, len(fens), clock() - started, trace_id))

        try:
            # Every game settles before a failure surfaces, so no finished game's write is cut off.
            results = await asyncio.gather(*(finish(r) for r in records), return_exceptions=True)
        finally:
            for task in tasks.values():
                task.cancel()
    failure = next((r for r in results if isinstance(r, BaseException)), None)
    if failure is not None:
        raise failure
    return Summary(graded=len(records), skipped=skipped, positions=len(fens))
