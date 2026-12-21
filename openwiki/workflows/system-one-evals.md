---
type: workflow
title: "System 1 evals: positions dataset, experiments and reports"
description: How the unpublished evals workspace member builds and uploads the Lichess+Stockfish positions dataset, runs System 1 experiments (Jev, OpenAI Decisions, opponent files) in LangSmith through a GatewayRanker target, scores rows and summaries (gate table, calibration), and records results as static TSX reports and a board renderer.
tags: [evals, system-one, langsmith, dataset, stockfish, lichess, reports]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-21T17:40:07.646Z
sources:
  - id: openwiki-source-5f219f204b3e870beec929d9
    resource: repo://.github/workflows/pages.yml
  - id: openwiki-source-db33746522a03b766fdba194
    resource: repo://apps/web/README.md
  - id: openwiki-source-50b51378a1829867080b74e7
    resource: repo://apps/web/render-preview.html
  - id: openwiki-source-19a42ef883802736914257fc
    resource: repo://apps/web/src/render/useParentMessage.ts
  - id: openwiki-source-03f6dd3375679341910a29c1
    resource: repo://apps/web/vite.config.ts
  - id: openwiki-source-45365f2c86c31e0ac34d4d86
    resource: repo://evals/datasets/positions/v1.manifest.json
  - id: openwiki-source-aa3e6650e2e2db69113e88b1
    resource: repo://evals/experiments/opponents/jev-terse.json
  - id: openwiki-source-ee41134d60a773825ca210b7
    resource: repo://evals/experiments/systemone-baseline.toml
  - id: openwiki-source-9b1c06bbd66d09d6f2f6ebe7
    resource: repo://evals/langchain_chess_evals/cli.py
  - id: openwiki-source-e1c1efda9f9d1e782880e2c9
    resource: repo://evals/langchain_chess_evals/positions/build.py
  - id: openwiki-source-ac826c0a0779e7d1a303af46
    resource: repo://evals/langchain_chess_evals/positions/examples.py
  - id: openwiki-source-bd1fe567ed29cea61e51a108
    resource: repo://evals/langchain_chess_evals/positions/labels.py
  - id: openwiki-source-dd1481527567d127eaff9121
    resource: repo://evals/langchain_chess_evals/positions/lichess.py
  - id: openwiki-source-e2858743b5f3d199508f65df
    resource: repo://evals/langchain_chess_evals/positions/sampling.py
  - id: openwiki-source-5810e8cb56d1d7ca29df1654
    resource: repo://evals/langchain_chess_evals/positions/schema.py
  - id: openwiki-source-8c34ce929a30f9c9e247c7fc
    resource: repo://evals/langchain_chess_evals/positions/upload.py
  - id: openwiki-source-1e593e9ea3114c009929aa6d
    resource: repo://evals/langchain_chess_evals/systemone/experiment.py
  - id: openwiki-source-f5c8fd59795ecae3b7e5d183
    resource: repo://evals/langchain_chess_evals/systemone/scoring.py
  - id: openwiki-source-cc240d4ef47d99b915b621de
    resource: repo://evals/langchain_chess_evals/systemone/summary.py
  - id: openwiki-source-5e7545ca4169c026613a92f3
    resource: repo://evals/langchain_chess_evals/systemone/target.py
  - id: openwiki-source-c5b4e34d336b7c9431470f11
    resource: repo://evals/pyproject.toml
  - id: openwiki-source-09e4fd34eaf58fd8da3d4f9c
    resource: repo://evals/README.md
  - id: openwiki-source-870591f79dbe4b2c6dd127a0
    resource: repo://evals/reports/README.md
  - id: openwiki-source-e692cd6822fa74125f42ade5
    resource: repo://evals/reports/scripts/build.mjs
  - id: openwiki-source-87c81c1e89e03b7c6c166c04
    resource: repo://evals/reports/src/experiments/2026-09-26-systemone-baseline.tsx
  - id: openwiki-source-36370075dcb568b00f808976
    resource: repo://evals/tests/systemone/test_scoring.py
  - id: openwiki-source-aeb0c61883b5c56bcd42135d
    resource: repo://evals/tests/test_live.py
  - id: openwiki-source-72b5d686f860ea86c8592080
    resource: repo://mise.toml
generated: { by: "openwiki/0.9.0", at: "2026-12-21T17:40:07.646Z" }
---

# System 1 evals: positions dataset, experiments and reports

`evals/` is a uv workspace member (`langchain-chess-evals`) that holds datasets and LangSmith experiments. It is never published: its classifiers include `Private :: Do Not Upload`. It depends on `langchain-chess` and `langchain-chess-systemone` (plus `langsmith`, `typer` and `zstandard` for the compressed Lichess dumps), but nothing imports it, so changing it never redeploys the agent. Its only entrypoint is the `lcchess-evals` Typer CLI (`langchain_chess_evals/cli.py`), which has two command groups, `positions` and `systemone`. The mise tasks wrap both.

The package is split along one boundary:

- **`positions/`** builds the labelled positions dataset. It knows nothing about System 1, so any move-choice eval can reuse it.
- **`systemone/`** runs System 1 experiments over that dataset: the target, the row scores and the summary metrics.

For what System 1 is (ranking, the `margin`/`confidence` gates, the tournament a capped model runs), see [System 1](../architecture/system-one.md). Opponent settings files are described in [Settings and model arguments](../concepts/settings-and-model-arguments.md).

## Commands

| mise task | CLI | Needs |
|---|---|---|
| `eval:positions:build` | `lcchess-evals positions build` | Stockfish, network (one-off) |
| `eval:positions:upload` | `lcchess-evals positions upload` | `LANGSMITH_API_KEY` |
| `eval:systemone` | `lcchess-evals systemone run` | `LANGSMITH_API_KEY` plus the gateway key |
| `eval:systemone:baseline` | `lcchess-evals systemone baseline` | same |

Every task runs through `uv run --all-packages`. All of them except `build` also pass `--env-file .env`. This page names the variables only. **Experiments call the real LLM Gateway, so they cost money and run only when you start them.** No test or CI job runs them.

## The positions dataset

The LangSmith dataset is named `langchain-chess-positions`. Each version is committed as `evals/datasets/positions/vN.jsonl` (one example per line), with `vN.manifest.json` beside it. Version `v1` has 2,200 positions from rated Lichess rapid and classical games. Stockfish labels each position at depth 16, with a line for **every legal move**. Build-time caches (Lichess downloads, the label cache and local run summaries) live in the gitignored `evals/.cache/`.

### Building a version

```mermaid
flowchart TD
  A["positions build --version vN"] --> B{"vN.jsonl or manifest exists?"}
  B -- yes --> X["BuildError: new build is a new version"]
  B -- no --> C["month_games: download, sha256 check, stream PGN"]
  C --> D["sample: filters, seeded plies, quotas per band and phase"]
  D --> E{"any bucket short?"}
  E -- yes --> Y["BuildError: raise max-months or lower quotas"]
  E -- no --> F["label: EnginePool, MultiPV 256, resumable cache"]
  F --> G["write vN.jsonl and vN.manifest.json"]
```

*Control flow of `build()` in `positions/build.py`.*

- **Never edit a version.** `build()` refuses to run if `vN.jsonl` or `vN.manifest.json` already exists. A new build is a new version (`--version v2`). Do not touch `v1`.
- **Source.** `lichess.py` downloads a month of the Lichess database (about 6 GB, CC0) into the cache. It checks the file against Lichess's published `sha256sums.txt` and writes a marker, so a checked copy is not hashed again. Months are read in order, starting from the pinned `--month` (default `2018-06`). The next month is fetched only when the current one runs out, up to `--max-months` (default 3).
- **Sampling** (`sampling.py`, pure) takes rated, standard-variant, non-abandoned games that have both ratings, a rapid or classical time class, and at least 20 plies. Positions come from ply 10 onwards, at most 2 per game, and each must have at least 2 legal moves. They are deduped by FEN without the move counters. Each position goes into a bucket by the rating band of the side to move (`<1200` … `2400+`) and by its phase (lila Divider thresholds). Every bucket gets an equal quota. A seeded `random.Random` picks the plies and deals each bucket's positions between the splits, filling `dev` first. So a given month and seed always produce the same rows, and a short bucket shortens `full`. If any bucket is still short after the allowed months, the build stops.
- **Splits.** `dev` has 40 positions per band (200 in total) for quick passes. `full` has 400 per band (2,000 in total). Change these with `--dev-per-band` and `--full-per-band`. Other options are `--seed` (default 7), `--workers`, `--depth` (default 16) and `--stockfish`.
- **Labelling** (`labels.py`) runs positions through `langchain_chess.engine.EnginePool` with `multipv=256`. That is more than the maximum number of legal moves (218), so every move gets its own line. `reference_from` raises `LabelError` if the engine's lines don't cover every legal move exactly. Each finished label is appended to a JSONL cache named after the grader's fingerprint. An interrupted build therefore resumes where it stopped, and changing the engine settings starts a fresh cache. Labelling runs in an `asyncio.TaskGroup`, so one failure cancels the rest before the cache closes. Expect roughly 1 to 3 minutes of Stockfish per position per core.
- **Manifest.** It records the source months with their URLs and sha256, the filters, the quotas, the seed, the engine name, settings and fingerprint, the git SHA (with a `-dirty` suffix when the tree has uncommitted changes), and counts per split, band and phase.

### Row shape and schemas

A row (`positions/examples.py`) holds:

- **`inputs`**: `RankRequest`'s shape without the seed, `{start_fen, moves, legal}`. `start_fen` is always the standard start position, and `moves` lists every move played so far in UCI.
- **`outputs`** (the reference): `evals` (each legal move's eval from White's side, as `{cp}` or `{mate, winner}`), `ranked` (the engine's order, best first), `best` (`ranked[0]`) and `top3` (`ranked[:3]`).
- **`metadata`**: game URL, month, both Elos, the mover's rating and band, time control and class, ply, phase, `legal_count`, `tactic` and `played_move` (the move the human played). `tactic` is true when the best move captures or checks, or beats the second-best move by at least 150 cp.

**Read the order from `ranked`, never from `evals`.** LangSmith returns object keys sorted, so the key order of `evals` means nothing once a row has been through LangSmith. `Reference.from_json` rebuilds the order from `ranked` and checks that it lists every move in `evals` exactly once.

`positions/schema.py` defines JSON Schemas for the inputs and outputs, including UCI patterns, uniqueness, and the `cp`/`mate` shapes. The dataset is created with these schemas, so LangSmith rejects a malformed example at upload with a 422 instead of failing later in an experiment. Metadata has no schema in LangSmith.

### Uploading

`upload` (`positions/upload.py`) syncs the committed JSONL into LangSmith:

1. If the dataset exists with **different** inputs or outputs schemas, upload stops with `UploadError`. It deliberately does not patch the schemas: LangSmith would re-check every stored example in one request, which fails with a 500 on a full dataset. **A schema change needs a new dataset.** Either delete the old one in LangSmith (its experiments go with it) or upload under another `--dataset`.
2. Otherwise, upload creates the dataset if it is missing, with the schemas, a description built from the manifest, and the manifest in its metadata.
3. Example ids are `uuid5`s of the row id, so a re-upload never duplicates rows. Upload creates new examples, updates changed ones and **deletes examples that are no longer in the file**. All three happen in batches of 500.
4. It PATCHes the description and metadata through the REST API, because the SDK has no dataset update. The metadata is **merged**, never replaced, so UI settings such as `iframe_config` survive.
5. It tags the latest dataset version with `vN`. Only this tag pins a version.

`--renderer-url` sets `iframe_config` (`{enabled: true, url}`) to the web UI's GitHub Pages copy of `render.html`, for example `https://darieldatoon.github.io/langchain-chess/render.html`, or to a fork's copy. Upload rejects anything that isn't an absolute `https://` URL, because LangSmith embeds nothing else. The flag has no default: without it, upload leaves the setting unchanged.

## Running System 1 experiments

```mermaid
sequenceDiagram
  participant CLI as lcchess-evals
  participant LS as LangSmith
  participant T as target
  participant R as GatewayRanker
  participant EV as evaluators
  CLI->>LS: list_examples split as_of tag
  CLI->>LS: aevaluate max_concurrency 4
  loop each example
    LS->>T: inputs
    T->>R: arank RankRequest seeded by position
    R-->>T: MoveDistribution or RankingFailed
    T-->>LS: outputs
    LS->>EV: systemone_row
  end
  LS->>EV: systemone_summary over all runs
  CLI->>CLI: write .cache/runs record and print headline table
```

*One experiment from `run_experiment` in `systemone/experiment.py`.*

### Specs, the grid and opponent files

An `ExperimentSpec` has a name, `model`, `style` (`rich` or `terse`), `max_options` (where `None` means the model's own cap) and `with_eval`/`with_nouls`. There are two ways to define one:

- **`systemone run`** takes either `--model` (for example `typesafe/jev-latest` or `openai/gpt-6-luna`, with an optional `--style` that defaults to `rich`) or `--opponent <file>`. It needs exactly one of the two. An opponent file already sets the style, so `--style` is refused alongside it. A style other than `rich` or `terse` is also refused. The eval-only controls are `--max-options`, `--split` (default `dev`), `--version` (default `v1`), `--dataset`, `--name` and `--concurrency`. The default name is the model's last path segment, then the style, then `-cap<N>` when a cap is set.
- **`systemone baseline`** reads `evals/experiments/systemone-baseline.toml` (or `--config`) and runs every `[[experiment]]` one after another, on `full` by default. It then prints one headline table. An entry either names `model`/`style` or gives `opponent` (a path relative to the TOML). Giving both is an error, and so is a style outside `rich`/`terse`.

Opponent files (`evals/experiments/opponents/*.json`) are the same settings files every surface reads, loaded with `langchain_chess_systemone.settings.load_file`. `ranker_settings` takes only what applies to ranking alone: `systemone_model`, `style`, `with_eval` and `with_nouls`. It ignores the gate, the LLM and the rules. The only committed opponent file is `jev-terse.json`, which sets `systemone_model` to `typesafe/jev-latest` and `style` to `terse`.

The baseline grid has four entries, run in this order:

- `jev-rich`: `typesafe/jev-latest` with rich descriptions.
- `jev-terse`: taken from the opponent file.
- `luna-rich`: OpenAI Decisions (`openai/gpt-6-luna`) with rich descriptions.
- `jev-rich-cap16`: a control that sets `max_options = 16`, which forces a 16-option tournament onto Jev. Comparing it with plain `jev-rich` shows what the tournament alone costs.

### The target

`systemone/target.py` calls a `Ranker` the way `SystemOneMiddleware` would. The default is `GatewayRanker(model, style=..., max_options=..., max_attempts=30, with_eval=..., with_nouls=...)`.

- **Deterministic seed.** `request_of` builds the `RankRequest` seed from a sha256 of `[start_fen, moves]`. Every run of an example therefore shuffles the tournament the same way, across models and runs.
- **Outputs** hold `ranked` (`{uci, probability}` in System 1's order), `confidence`, `margin`, `tournament`, `finalists`, `heats`, `requests`, token counts, `latency_ms` and `error`.
- **Failure is a miss.** A `RankingFailed` after retries becomes an empty `ranked` with `error` set. It still reports the call count and the elapsed time. This mirrors the middleware falling back to the LLM.

**Concurrency must stay at 4** (`MAX_CONCURRENCY`). The gateway once capped SemIf at about 70 rankings a minute, then refused everything for 40 s or more with no `Retry-After`. The source comment warns that it may do the same to any classifier. The old harness hit 429s at 8. `max_attempts=30` retries for up to about 2 minutes (backoff caps at 4 s), so a rate limit doesn't turn into a ranking failure that scores as a miss.

Examples are listed with `as_of=<tag>` and `splits=[split]`, so every experiment runs against a pinned dataset version. Experiment metadata records the model, style, effective `max_options`, flags, dataset, version, split and git SHA. The experiment prefix is `systemone-<name>`.

### Row scores

`systemone/scoring.py` is pure. `row_scores` returns `ROW_METRICS`. A value of `None` means the score doesn't apply, and it is left out of what LangSmith receives.

| Score | Meaning |
|---|---|
| `recall@1/3/5/8` | Stockfish's best move is in System 1's top k |
| `top3_in_top5` | Any of Stockfish's top 3 is in System 1's top 5 |
| `human_match@1` | System 1's top move equals `played_move` |
| `cp_loss` | cp loss of System 1's top move against the best move, from the mover's side, capped at `CP_CEILING` (1,000). `None` if nothing was ranked. |
| `win_pct_loss` | The same loss in win percentage |
| `finalist_recall`, `finalist_top3` | Tournament rows only: did the heats keep Stockfish's best move, or any of its top 3? |
| `error`, `requests`, `latency_ms`, `input_tokens` | Cost and reliability. `input_tokens` is `None` if any call lacked a count. |

After a tournament only the finalists come back, so a move knocked out in the heats counts as a miss for recall@k. The `finalist_*` scores isolate what the heats lose.

### Summary metrics

`systemone/summary.py` is also pure. The summary evaluator builds a `Scored` row for each run that has outputs. `summarize` then computes keys of the form `metric|group`:

- **Groups:** `all`, `band=<band>`, `phase=<phase>`, and the legal-move-count split: `legal<=16` (a single ranking) versus `legal>16` (a tournament for a model capped at 16 options). Each group also gets `n|group`.
- **Row metrics:** the plain mean of each row score, ignoring `None`.
- **Gate table** (for `all` and the two legal groups only): for each of `margin` and `confidence`, at thresholds 0.5, 0.6, 0.7, 0.8, 0.9 and 0.95, it reports `gate.<signal>>=<t>.kept` and `.accuracy`. `kept` is the share of *all* rows whose signal clears the threshold, meaning System 1 would play alone. `accuracy` is recall@1 among the kept rows. A failed ranking has no signal, so it is never kept.
- **Calibration** (same groups): for each signal decile, the row count `.n` and the top-1 `.accuracy`. A value of exactly 1.0 falls in the last decile.

Means are plain means over the stratified set: every band and phase has the same weight, not a weight in proportion to how often it occurs on Lichess. The experiment description says this too.

After the run, `run_experiment` writes `{name, url, spec, metadata, summary}` to `evals/.cache/runs/<experiment>.json`. If the summary evaluator did not run, `run_experiment` raises. The CLI prints `headline_table`, a Markdown table of selected keys with a link to each experiment's comparison URL. The keys include recall@1/5, cp loss, recall@1 on each side of the tournament split, finalist recall, the margin ≥ 0.9 gate, requests, tokens and errors.

## Seeing outputs as a board

LangSmith shows outputs as JSON. The web app also builds `render.html`, a [custom output renderer](https://docs.langchain.com/langsmith/custom-output-rendering) for this dataset. The web UI's GitHub Pages site serves it at `https://darieldatoon.github.io/langchain-chess/render.html` (that is, `/<repo>/render.html`), because LangSmith embeds only `https` pages. It is a second Vite build input next to `index.html`. The Pages workflow sets `BASE_PATH` to the repository path, and a local build with no `BASE_PATH` puts it at the root of `apps/web/dist`.

The renderer draws Stockfish's best move and top 3 as arrows, with every move's eval. It draws System 1's picks as arrows with probability bars, confidence, margin and the tournament. LangSmith posts `{type: "output" | "reference", data, metadata: {inputs}}` into the iframe. The page fetches nothing and accepts messages only from the window that embeds it, not from a fixed origin, because self-hosted LangSmith can live on any origin. The renderer shows up in experiment runs, the compare view and annotation queues, but not in the dataset's Examples tab. Turn it on with `upload --renderer-url` as described above, and turn it off in LangSmith (⋮ → Custom Output Rendering). LangSmith can't reach `vp dev`, so for local work open `http://localhost:5173/render-preview.html` while `vp dev` is running. That page embeds the renderer four times and posts real sample messages from `preview/samples.ts`, as LangSmith would. It is not a build input, so it is never deployed. See [Web frontends](../architecture/web-frontends.md).

## Static reports

`evals/reports/` is a pnpm package that turns experiment results into dated, self-contained HTML pages, built with Macaw and `chess-ui`. JavaScript, CSS and fonts are all inlined, so you can open a page straight from disk.

- A report is `src/experiments/<date>-<name>.tsx`. It exports `title` and a default component. Its data sits as constants at the top, copied from LangSmith or a run record, and every figure on the page is computed from those constants rather than typed into the prose. The report must say where the data came from and link to it. Shared pieces live in `src/components/` (`ReportHeader`, `Section`, `Answer`, `MetricCard`, `RunBarChart`, `DataTable`, `PositionExample`).
- `pnpm --dir evals/reports build` builds only the reports that have no HTML yet. `build <substring>` rebuilds the reports whose names match. The script warns about any built page whose source has disappeared. Commit both the `.tsx` and the built `experiments/<name>.html`.
- Read results as patterns in an experiment's summary metrics in LangSmith (groups, gates, calibration), not from individual runs. The example positions in a report illustrate a pattern; they don't establish one.
- **A report is a snapshot.** Nothing regenerates it, and a later run gets a new report instead of an edit. The existing example, `2026-09-26-systemone-baseline.tsx`, covers an earlier five-run baseline of SemIf and Jev on `full`. The grid has changed since then, and the report stays as it was written.

## Tests

The Python tests (`evals/tests/`) are part of `mise run test`, with its 100% coverage gate. They use fakes for Stockfish, Lichess and LangSmith (see `langchain_chess_evals/testing.py` and [Testing conventions](../testing/testing-conventions.md)). The most useful ones:

- `tests/systemone/test_scoring.py` pins the metric semantics: the best move ranked second, losses capped and taken from the mover's side (Black to move), a tournament that lost the best move in the heats, and a failed ranking that scores as a miss.
- `test_summary.py`, `test_experiment.py` and `test_target.py` cover grouping, gates, calibration, the grid and opponent parsing, and the failure outputs.
- `tests/positions/` covers sampling determinism, label caching, sync planning and schema checks.

`mise run test:live` (`-m live`) is opt-in and costs a few cents. It loads `.env` and is never part of `mise run test`. It runs one real Jev ranking (`GatewayRanker("typesafe/jev-latest")`) of the starting position through the target, and checks that there is no error, no tournament, and that all 20 legal moves are ranked. It also checks that LangSmith enforces the dataset schemas with a 422, using a throwaway dataset that it deletes afterwards.

In `evals/reports`, report pages are left out of the coverage gate: `tests/reports.test.tsx` only checks that each one renders. The shared components are tested at 100%.

## Rules to keep when changing this area

- A new dataset build is a new version file and tag. Never edit `v1.jsonl` or its manifest.
- A change to `INPUTS_SCHEMA`/`OUTPUTS_SCHEMA` needs a new (or a deleted and recreated) LangSmith dataset. Upload will not patch schemas.
- Read engine order from `ranked`, never from the key order of `evals`.
- Keep `max_concurrency` at 4 and the ranker's high `max_attempts`, so gateway 429s don't score as misses.
- Keep the target's position-derived seed, so runs stay comparable.
- Live experiments and `test:live` cost money and are opt-in.
