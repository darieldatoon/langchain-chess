"""A graded game's Stockfish pass as a LangSmith trace: the run its grades say they came from.

One `stockfish-grader` root per graded game, holding the engine, its settings and their
fingerprint, and one child per ply holding that move's analysis. Each move's grades name its
child as their source run; the game's accuracies and review name the root. Pure: nothing is
sent here (see `LangSmithStore.trace`).
"""

from collections.abc import Mapping
from datetime import datetime
from typing import TYPE_CHECKING

from langchain_chess.engine import Grader
from langchain_chess.grading import GameGrade, PlyGrade, eval_json
from langchain_chess.state import JSONValue
from langchain_chess_cli.grade.records import GameRecord, source_info

if TYPE_CHECKING:
    from langsmith.run_trees import RunTree

GRADER_RUN = "stockfish-grader"
GRADER_PROJECT = "langchain-chess-grader"
"""Not an agent environment's project: grader runs aren't agent runs."""


def _ply_outputs(grade: GameGrade, ply: PlyGrade) -> dict[str, JSONValue]:
    return {
        "best_move": ply.best_move,
        "quality": ply.quality,
        "cp_loss": ply.cp_loss,
        "win_pct_loss": round(ply.win_pct_loss, 2),
        "accuracy": round(ply.accuracy, 1),
        "eval_before": eval_json(grade.evals[ply.ply]),
        "eval_after": eval_json(grade.evals[ply.ply + 1]),
        "lines": [{"eval": eval_json(line.eval), "pv": list(line.pv)} for line in ply.lines],
    }


def grader_trace(
    record: GameRecord,
    grade: GameGrade,
    grader: Grader,
    *,
    project: str,
    generation: str,
    began: datetime,
    ended: datetime,
    analysed: Mapping[str, datetime],
) -> "RunTree":
    """The game's grader trace, in `project`. It runs from `began`, when its positions were
    queued, to `ended`; each ply's child ends when its positions' analyses came back, by
    `analysed` (FEN to time).
    """
    from langsmith.run_trees import RunTree

    info = source_info(grader)
    root = RunTree(
        name=GRADER_RUN,
        run_type="chain",
        project_name=project,
        start_time=began,
        inputs={
            "thread_id": record.thread_id,
            "start_fen": record.start_fen,
            "moves": list(record.moves),
            "outcome": record.outcome,
        },
        extra={
            "metadata": {
                **info,
                "thread_id": record.thread_id,
                "agent_project_id": record.last_run.project_id,
                "agent_run_id": record.last_run.id,
            }
        },
    )
    for ply in grade.plies:
        fens = (record.positions[ply.ply].fen, record.positions[ply.ply + 1].fen)
        child = root.create_child(
            name=f"ply {ply.ply}: {ply.played}",
            run_type="tool",
            start_time=began,
            inputs={
                "ply": ply.ply,
                "side": ply.side,
                "fen": fens[0],
                "played": ply.played,
            },
            extra={
                "metadata": {
                    **info,
                    "ply": ply.ply,
                    "agent_run_id": record.ply_runs[ply.ply].id,
                }
            },
        )
        child.end(
            outputs=_ply_outputs(grade, ply),
            end_time=max((analysed[f] for f in fens if f in analysed), default=ended),
        )
    root.end(
        outputs={
            "accuracy": {s: None if a is None else round(a, 1) for s, a in grade.accuracy.items()},
            "plies": len(grade.plies),
            "final_eval": eval_json(grade.evals[-1]),
            "generation": generation,
        },
        end_time=ended,
    )
    return root
