---
type: operations runtime evidence
title: Runtime behavior and failure modes
description: How a turn of the chess graph (deployed as langchain-chess-app) fails and recovers at runtime. Covers stalled-stream retries, provider errors (context overflow, rejected reasoning effort), illegal-reply retries, the pending-turn resume path, System 1 ranking failures, settings validation, memory eligibility, the System 1 HTTP client pools' lifetime, what the web UI and the UCI adapter do on failure, sign-in failures (refused or expired sign-in, unreachable server), and how to read LangSmith traces and recorded cost against the code.
tags: [runtime, failure-modes, retries, langsmith, traces, latency, operations, systemone, turn-lifecycle, sign-in]
sources:
  - id: openwiki-source-b9886f4aee6bc16bdaea61ff
    resource: repo://apps/server/langchain_chess_server/app.py
  - id: openwiki-source-d6b546398e3b1c03ecb0494a
    resource: repo://apps/server/langchain_chess_server/auth.py
  - id: openwiki-source-72cff634549a72fbc164bc15
    resource: repo://apps/server/langchain_chess_server/clients.py
  - id: openwiki-source-65aad166aa88a58cc7a8319a
    resource: repo://apps/server/langchain_chess_server/context.py
  - id: openwiki-source-c9b903d37e22daedc4499a4b
    resource: repo://apps/server/langchain_chess_server/graph.py
  - id: openwiki-source-e3b0d2af80ee0702b2be4a6b
    resource: repo://apps/server/langchain_chess_server/settings.py
  - id: openwiki-source-85a241004b3536de61fe173c
    resource: repo://apps/server/tests/test_clients.py
  - id: openwiki-source-fde4d91838391ae51474c06b
    resource: repo://apps/web/src/auth/check.ts
  - id: openwiki-source-5709a1f77481433dd9c7eea2
    resource: repo://apps/web/src/auth/oauth.ts
  - id: openwiki-source-719b637a177dbbcf7dbcdcbb
    resource: repo://apps/web/src/auth/SignIn.tsx
  - id: openwiki-source-080933253640cf8c93f7692b
    resource: repo://apps/web/src/auth/useSession.ts
  - id: openwiki-source-6c16a0bf13a1dee1d6a311ca
    resource: repo://apps/web/src/commands.ts
  - id: openwiki-source-122f779bf6eb18ae91667e7f
    resource: repo://apps/web/src/components/NewGameDialog.tsx
  - id: openwiki-source-63a59ecdfb2c0567127b7b6f
    resource: repo://apps/web/src/format.ts
  - id: openwiki-source-7f2e3520a656d432bb97cc86
    resource: repo://apps/web/src/modelFacts.ts
  - id: openwiki-source-3cb426dd15d324cb1ef8679d
    resource: repo://apps/web/src/settings.ts
  - id: openwiki-source-b4f2241e9aa3978bf00a2fd9
    resource: repo://apps/web/src/Table.tsx
  - id: openwiki-source-611421396243f4b643f6d94a
    resource: repo://apps/web/src/useGame.ts
  - id: openwiki-source-3ae14faf8cc85a90b40ed182
    resource: repo://libs/chess/langchain_chess/agent.py
  - id: openwiki-source-65bee4ff16ecbe51243c1e47
    resource: repo://libs/chess/langchain_chess/chat_models.py
  - id: openwiki-source-ddd9015cc3a195fb1a1753fe
    resource: repo://libs/chess/langchain_chess/errors.py
  - id: openwiki-source-fc393bc7c06df7c3f85ece92
    resource: repo://libs/chess/langchain_chess/middleware/core.py
  - id: openwiki-source-85ad0c871015c0f31a99e9a2
    resource: repo://libs/chess/langchain_chess/middleware/stall_retry.py
  - id: openwiki-source-4a4d83b98e02f02b6b258e76
    resource: repo://libs/chess/langchain_chess/middleware/summarization.py
  - id: openwiki-source-b97343132cd8bf8377dc9677
    resource: repo://libs/chess/langchain_chess/model_arguments.py
  - id: openwiki-source-6c9b823f6aaa5fb3802d7fae
    resource: repo://libs/chess/langchain_chess/pricing.py
  - id: openwiki-source-cf036aa5f44c795ee62f143f
    resource: repo://libs/chess/langchain_chess/recorder.py
  - id: openwiki-source-15c007567b3e97d780416043
    resource: repo://libs/chess/tests/test_commands.py
  - id: openwiki-source-2c6a2617bc273a5be95fdd7d
    resource: repo://libs/chess/tests/test_contract.py
  - id: openwiki-source-4611e49b3e9b4d2d0edd598c
    resource: repo://libs/chess/tests/test_lifecycle.py
  - id: openwiki-source-8e81257c38c3fd82d7e2deaa
    resource: repo://libs/chess/tests/test_pricing.py
  - id: openwiki-source-20ebabb38d27c2e3522a9062
    resource: repo://libs/cli/langchain_chess_cli/uci/completion.py
  - id: openwiki-source-c228b1f5ddeb31cb2374ed59
    resource: repo://libs/systemone/langchain_chess_systemone/agent.py
  - id: openwiki-source-da31c97609245bd912dec2c7
    resource: repo://libs/systemone/langchain_chess_systemone/decisions.py
  - id: openwiki-source-3c3f476720af9ceef23b678d
    resource: repo://libs/systemone/langchain_chess_systemone/middleware.py
  - id: openwiki-source-79af0d552c660a058f4241b8
    resource: repo://libs/systemone/langchain_chess_systemone/ranker.py
  - id: openwiki-source-21de6a067affac443ab60933
    resource: repo://libs/systemone/langchain_chess_systemone/settings.py
  - id: openwiki-source-0e44d1e7d0101f3027cd3f67
    resource: repo://libs/systemone/tests/test_middleware.py
generated: { by: "openwiki/0.9.0", at: "2026-12-21T17:40:07.646Z" }
verified:
  - by: openwiki/0.9.0
    at: 2026-12-21T17:40:07.646Z
---

# Runtime behavior and failure modes

This page covers what happens at runtime when a turn of the `chess` graph goes wrong, and how
it recovers. It also explains how to read production traces in the LangSmith project
`langchain-chess-app` against the code. Static design is covered on these pages, and each of them
links back here for its runtime notes:

- [turn lifecycle](../architecture/turn-lifecycle.md): turn states, retries, finalization
- [System 1](../architecture/system-one.md): the gate, tournaments, frozen decisions
- [Agent Server adapter](../integrations/agent-server.md): graph factory, settings, deployment
- [models, gateway and cost](../concepts/models-gateway-and-cost.md)
- [decisions](../concepts/decisions.md): recorded measurements (prompt size, caching)
- [prompt and memory](../concepts/prompt-and-memory.md)

Statements carry one of three labels:

- **Observed:** read directly from sampled traces.
- **Correlated:** tied to source code this page cites.
- **Hypothesis:** a change or check that still needs verifying.

## Status of trace evidence

- **Observed:** none. The LangSmith sample for this refresh could not be read from this worker
  (no raw-item access), so the page still reports **no** trace counts, latencies, token totals or
  error signatures. Everything below comes from the code (**Correlated**). None of it is a
  production measurement, and the sample shows no failing traces only in the sense that none
  were available to inspect.

## Failure map at a glance

```mermaid
flowchart TD
  Run["Run starts"] --> Ctx{"resolve_context validates settings"}
  Ctx -- invalid --> Fail1["Run fails before any turn opens"]
  Ctx -- ok --> Build{"build_agent"}
  Build -- "memory without input limit" --> Fail2["ChessContractError"]
  Build -- "effort on a model that takes none" --> Fail4["ModelArgumentsError"]
  Build -- "TypeSafe creds missing" --> Fail3["ValueError from settings"]
  Build -- ok --> Life["ChessCore opens or resumes a turn"]
  Life --> S1{"System 1 ranks"}
  S1 -- "RankingFailed, hybrid" --> Skip["skipped, LLM plays unaided"]
  S1 -- "RankingFailed, systemone policy" --> Pend["Run fails, turn stays pending"]
  S1 -- "played" --> Commit["Finalize and commit"]
  S1 -- shortlist --> LLM{"Model call"}
  Skip --> LLM
  LLM -- "stream stall, first time" --> LLM
  LLM -- "second stall or provider error" --> Pend
  LLM -- overflow --> Budget["ContextBudgetError, turn pending"]
  LLM -- "effort rejected" --> Effort["ReasoningEffortError, turn pending"]
  LLM -- "illegal reply, budget left" --> LLM
  LLM -- "illegal reply, budget spent" --> Resign["Resign with illegal_moves"]
  LLM -- "legal reply" --> Commit
  Pend --> Retry["Empty submit resumes the turn"]
  Budget --> Retry
  Effort --> Retry
  Retry --> Life
```

*Where a run can fail, and which failures leave a pending turn that an empty submit resumes.*

## Before a turn: settings validation and graph construction

- **Settings resolution.** `resolve_context` (`apps/server/langchain_chess_server/context.py`)
  reads the assistant's `context` first and then `config["configurable"]`. Each source is
  migrated to the current settings `VERSION` with unknown keys dropped (the server puts its own
  keys in `configurable`), and a source without `version` is read as the current one.
  `resolve` (`libs/systemone/langchain_chess_systemone/settings.py`) merges them, later source
  winning, and removes explicit nulls, so a null resets that setting to its default (every
  nullable setting defaults to null). The merged values are then validated by the strict
  `ChessContext` model, so a mistyped or out-of-range setting fails the run up front, before any
  turn opens. The graph's context schema, `ChessContextInput`, is deliberately lenient: LangGraph
  does not validate it, which lets an assistant saved by an older version still run.
- **Defaults.** `ChessContext` (settings version 3) defaults to policy `hybrid`, model
  `langsmith:baseten/zai-org/GLM-5.3-Flash` with no `reasoning_effort` and empty `model_kwargs`,
  `memory` off, `threshold=0.9` with the `margin` gate, `tournament_threshold` unset, `k=5`,
  `systemone_model="typesafe/jev-latest"` (Jev), and `with_eval` and `with_nouls` off. The
  version-3 migration exists because the gateway retired SemIf: settings that name a `semif-`
  model, or a partial source that omits `systemone_model`, play Jev.
- **Policy shapes.** `build_agent` (`libs/systemone/langchain_chess_systemone/agent.py`) builds
  no chat model for `policy="systemone"`, so memory is ignored, and that policy's
  `SystemOneMiddleware` gets both thresholds set to 0 and `has_model=False`, so System 1 always
  plays. `policy="llm"` gets `NoSystemOne` on the server (which builds with
  `fixed_topology=True`), keeping the node but ranking nothing.
- **Server model arguments.** The server builds the model with `surface="server"`
  (`server_model` in `graph.py`), which holds back more of `model_kwargs` than local surfaces:
  only an allowlist of request arguments passes (`libs/chess/langchain_chess/model_arguments.py`).
- **Model argument checks.** `chat_model` (`libs/chess/langchain_chess/chat_models.py`) refuses,
  with `ModelArgumentsError`, a `reasoning_effort` for a model the effort catalog (`takes_effort`)
  knows takes none, and an output limit that fills the model's whole context window. Both fail
  while the graph is built, before the first provider call, instead of as a provider 400.
- **Credentials.** The System 1 client depends on `systemone_model`. An `openai/<model>` name is
  OpenAI Decisions and takes its credentials and URL from `LANGSMITH_GATEWAY*`, like the chat
  models. Any other name is TypeSafe, and building its ranker calls `ServerSettings.typesafe()`,
  which raises `ValueError` if `TYPESAFE_API_KEY` or `TYPESAFE_BASE_URL` is missing. A gateway or
  TypeSafe variable that is set but blank is also rejected, so a blank gateway key never silently
  falls back to the tracing key (`apps/server/langchain_chess_server/settings.py`).
- **Reads never build a runnable agent.** When the server calls `make_graph` without an execution
  runtime (to read or update state, or to describe the graph), it returns `shape()`. That graph
  has every node switched off and needs no model, clients or credentials.

## Memory eligibility

- Summarization runs only with `memory=True` (a boolean since settings version 2).
  `create_chess_agent` appends `ChessSummarization` only then; with `fixed_topology` it appends a
  no-op `NoSummarization` that keeps the graph shape. The default is `memory=False`, so under
  default settings no summary calls happen.
- The trigger is 70% of the model's input limit (`DEFAULT_TRIGGER = ("fraction", 0.7)`), counting
  the system prompt and the turn's message. At least `2 * max_retries + 2` recent messages are
  kept so one turn's attempts survive.
- `chat_model` gives gateway models a profile whose `max_input_tokens` is the known context
  window minus the output budget. `build_agent` raises `ChessContractError` when memory is on for
  a model that has no known input limit, and `ChessSummarization.check_room` rejects a system
  prompt that alone reaches the trigger.
- The web new-game dialog asks `GET /model-facts?model=…` (the server's one custom route, sent
  with the tab's session headers), which returns `max_input_tokens` (from the cached
  `model_limit` in `graph.py`, null when the model has no known limit or cannot be built) and
  `takes_effort`. It offers memory only when an input limit is known, and sends no reasoning
  effort for a model known to take none (`apps/server/langchain_chess_server/app.py`,
  `apps/web/src/modelFacts.ts`). A non-OK response, a malformed body or a network error reads as
  "nothing known" (`kind: "failed"`), not as a fact about the model.
- Summary calls run in `before_model`, outside `ChessCore.wrap_model_call`. Their `Call`s go
  onto the turn record together with the message rewrite, but their time does not count toward
  `turn.latency_ms`. Summary calls go through the same `provider_errors()` translation as move
  calls.

## During a turn: model errors, retries and resume

```mermaid
stateDiagram-v2
  [*] --> pending: turn opens
  pending --> pending: illegal reply, feedback added
  pending --> committed: legal proposal finalized
  pending --> terminal: resignation or game end
  pending --> abandoned: new position request or resign command
  pending --> pending: run fails, empty submit resumes
  committed --> [*]
  terminal --> [*]
  abandoned --> [*]
```

*Turn status transitions that matter for failure handling. A failed run leaves the turn `pending`.*

- **Stalled response streams.** `StallRetry` (`libs/chess/langchain_chess/middleware/stall_retry.py`)
  is a `ModelRetryMiddleware` with `max_retries=1`, `initial_delay=0` and `on_failure="error"`.
  It retries only what `stall_errors()` returns: `langchain_openai.StreamChunkTimeoutError`
  (every `langsmith:` gateway model is a `ChatOpenAI`), or nothing when `langchain_openai` is not
  installed. It is appended last in the stack, so it sits inside `ChessCore.wrap_model_call`
  (`ChessCore` is first and its wrapper outermost). A retry therefore repeats only the provider
  call, in the same turn, without an illegal-reply feedback message. A stalled attempt records no
  `Call`, because usage would have arrived in the final chunk. A second stall re-raises, and the
  run fails with the turn pending. Per the module's comment, each stall has already waited out
  langchain-openai's 120 s chunk timeout, so a double stall can hold a turn for about four minutes
  before the web shows Retry (arithmetic from the comment, not a measurement).
- **Illegal or unparseable replies.** `ChessCore._parse` rejects a reply that has no parseable
  move or names a move outside `allowed_moves`. While `illegal_attempts < max_retries` (default
  3, `create_chess_agent`) it appends a feedback message and jumps back to the model. After that
  it sets a resignation `terminal_intent` with reason `illegal_moves`. The counter is stored on
  the durable turn record, so a resume after a provider error keeps the remaining budget. A turn
  therefore gets at most four parsed replies. An empty reply is replaced with `EMPTY_REPLY` so the
  feedback can say the reply was empty.
- **Provider errors.** If the model call raises (after `StallRetry` gives up, or for any
  non-stall error) before any response has been recorded, the error propagates and the run fails
  with the turn still `pending`.
- **Errors after a completed call.** If a wrapper inside the model call records a response and
  then fails, `wrap_model_call` keeps the completed `Call`s on the turn and writes a
  `failed_call` marker. `after_model` then re-raises the original error in the same run. The
  error itself is kept only in the middleware instance's memory. A later resume does not have it,
  so it clears the marker and calls the model again instead of re-raising forever.
- **Translated provider rejections.** `wrap_model_call` runs the handler inside
  `provider_errors()` (`libs/chess/langchain_chess/errors.py`). An exception whose text looks like
  context overflow ("prompt is too long", "context length", and so on) is re-raised as
  `ContextBudgetError`. A provider 400 about the reasoning effort (its `param` is
  `reasoning.effort` or `reasoning_effort`, or with no `param` the message mentions "effort") is
  re-raised as `ReasoningEffortError`, whose message tells the user to remove the effort from the
  settings and model arguments. Because the translation happens inside the wrapper, it also
  applies when the error follows a completed call. Either way the turn stays pending.
- **Resume.** An empty submit with a pending turn goes to `ChessCore._retry`. If a validated
  `proposal` or `terminal_intent` is already in state, the run jumps straight to finalization
  and does not call the model again. Otherwise it clears the decision fields and restores
  `allowed_moves` from `initial_allowed`. Resending the same request (the same chat message id or
  position fingerprint) also retries the pending turn.
- **Commands while a turn is pending.** A `resign <side>` message is handled before the
  pending-turn check: it abandons the pending turn, discards any decision it saved, and ends the
  game. A draw offer, or any other new chat message, is rejected with "finish or retry the pending
  turn first". A new `position` request abandons the pending turn and opens a fresh one.
- **Forced moves.** When the turn opened with exactly one legal move, `ForcedMoveMiddleware`
  proposes it and no model is called.

## System 1 failures

- **Two clients, one retry envelope.** `systemone_model` picks the client: `openai/<model>` is
  OpenAI Decisions behind `DecisionsClassifier`, built with `max_retries=0` so the OpenAI client
  does not retry on its own; anything else is a `TypeSafeClassifier`. Retries, validation,
  tournaments and tracing stay in `GatewayRanker` for both.
- **Retry envelope.** `GatewayRanker._ask` and `_aask` retry only transient errors (rate limit,
  connection, timeout and internal server errors from either TypeSafe or OpenAI):
  `max_attempts=3` in total, with `backoff_seconds` of 0.5 s and then 1 s between attempts. Other
  errors and malformed answers (including a Decisions refusal, which leaves the answer missing)
  fail at once. The server's classifiers use the shared pools' HTTP clients, which have a 15 s
  timeout (`TIMEOUT_S`). A request whose three attempts all time out therefore blocks for about
  46.5 s before `RankingFailed`. That figure is arithmetic from the constants, not a measurement.
- **Tournaments are rare with the shipped models.** A tournament (heats, then a final: two
  sequential requests, so twice the worst case) happens only when the legal moves exceed the
  model's per-request cap. Jev (`typesafe/jev-`) and Decisions (`openai/`) allow 255 options,
  more than any chess position has legal moves; other TypeSafe classifiers get a conservative 16.
- **Hybrid degrades, System-1-only fails.** On `RankingFailed`, `_after_ranking` freezes a
  `skipped` decision when `has_model` is true and the LLM plays without candidates. With
  `has_model=False` (`policy="systemone"`) the error is re-raised, so the run fails and the turn
  stays pending.
- **Skipped time is recorded.** `RankingFailed` carries `elapsed_ms` and the calls that completed
  before the failure. The `skipped` decision stores both, so
  `Ply.meta["SystemOneMiddleware"].latency_ms` shows the time lost to a failed ranking, and that
  time is also folded into the turn's latency.
- **Frozen per turn.** The decision is keyed to the turn id and replayed on every retry. A resume
  never re-ranks, so a retry cannot flip the gate and does not count ranking time or calls twice.

## Client pool lifetime

- The System 1 classifiers share two `ClientPool`s per process, both with a 15 s timeout: `POOL`
  holds `httpx2` clients for TypeSafe, and `DECISIONS_POOL` holds `httpx` clients for OpenAI
  Decisions. They live in `clients.py` rather than `graph.py` because langgraph loads `graph.py`
  under a generated module name, and a pool kept there would exist once per copy.
- `get()` creates a pool's sync and async client pair on first use. A lock makes sure that
  concurrent first uses create only one pair.
- The FastAPI app's `lifespan` closes both pools on shutdown. The Agent Server merges that
  lifespan with its own. `aclose` closes both clients if a pair exists, and the next `get()`
  creates a fresh pair (`apps/server/tests/test_clients.py`, run for each pool).

## What the web UI shows

- **Submits.** Every submit (`apps/web/src/useGame.ts`, `send`) uses `multitaskStrategy:
  "reject"`. It carries the game's recorded settings in `config.configurable` (built by
  `configurableOf` in `apps/web/src/settings.ts`: `version` first, then every setting key), plus
  `WEB_TRACE` (`run_name: "chess-web"`, tag `web`) and metadata `surface: "web"`.
- **Commands are idempotent messages.** Moves, `go`, `resign <side>` and `draw <side>` are sent
  as chat messages whose id is fixed per (ply, content) within one game, so a resend is a no-op
  on the server. A game from a non-standard root opens with a single `position` packet instead;
  until the server accepts that root, Retry resends the identical packet, and a rejection of it
  offers "Change position".
- **Rejected commands.** When `ChessCore` rejects a command, it writes the reason to state
  `error`. The table (`apps/web/src/Table.tsx`) shows it as a dismissible "Move rejected" banner.
  Each new command re-arms the banner.
- **Failed runs.** A run failure arrives as the stream's error, or as a submit error if it
  failed before reaching the stream. It is shown as an inline error message, and a stopped
  pending reply card shows it too. A 401 or 403 from the Agent Server also shows a "Sign-in
  needed" warning banner, which says the server refused the request and offers "Open settings"
  so the user can sign out and sign in again. The check (`isAuthError` in
  `apps/web/src/format.ts`) accepts a 401/403 `status`, or the SDK's own refused-request message,
  which is matched with an anchored pattern so that a model provider's 401 inside a failed run does
  not look like the browser's credentials. A "run already in flight" rejection is dropped
  silently.
- **Pending turns.** When the last turn is `pending`, the board locks and the opponent's strip
  offers a **Retry** button instead of "Ask opponent to move". It sends empty input (`retry`),
  because a fresh `go` would be rejected while a turn is pending. Resign stays available (it
  abandons the pending turn); draw offers do not. The human's move is shown optimistically until
  the run settles, whether it succeeds or fails.
- **Lost replies.** When a request gets no answer at all (the SDK's `ConnectionError`,
  `isLostReply` in `format.ts`), the run may still be going, or already done, on the server,
  because a POST is never resent. `useGame` reads the thread again once per such error, which
  shows what the server kept and joins the run if it is still going. If that read shows the turn
  committed, the error is cleared and not shown as a failure. If the turn is still `pending`, the
  error stays and Retry resumes the turn.
- **Thread loading.** A game whose thread fails to load shows "Couldn't load this game" with a
  Reload button, and the board stays locked. The SDK settles a 404 as an empty load with no
  error. Without a session this reads as "This game isn't on the server". When signed in it reads
  as "This game belongs to another player", because the server answers another player's game
  with the same 404 as a missing one (see below). A thread whose recorded settings can't be read
  can only be viewed.

## Sign-in and access failures

- **Server side.** `authenticate` (`apps/server/langchain_chess_server/auth.py`) only sees
  requests that carry an `Authorization` header. Requests without one (API keys) go to
  LangSmith's own key check (`allow_langsmith_api_keys`). A missing bearer token, or one whose
  signature, issuer, audience or expiry fails verification, gets 401. A valid token issued to
  another OAuth app, or to an account outside the allowed organization, gets 403. With
  `OAUTH_CLIENT_ID` or `ALLOWED_ORGANIZATION_ID` unset (blank counts as unset), every sign-in
  token is refused and the deployment takes API keys only.
- **Per-game access.** A game is a thread owned by the player who started it (`metadata.owner`,
  their LangSmith user id). A player who tries to read someone else's game gets a 404, the same
  answer as for a thread that doesn't exist. Writing assistants, crons or the store as a player
  gets a 403 ("Only Studio can do this"). An API key that belongs to no user (some service keys)
  gets a 403 asking for a personal access token. Studio, and `langgraph dev` without sign-in,
  see every game.
- **Access check in the web app.** `checkAccess` (`apps/web/src/auth/check.ts`) probes
  `POST /assistants/search` with `limit: 1`. Any status other than 401 or 403 counts as access.
  A 401 or 403 with no session is "Sign-in needed"; with a session it is "Sign-in refused" and
  shows the server's `detail`. A fetch that throws is "Server unreachable".
- **On load.** `useSession` first resumes an OAuth sign-in, then a stored API key, then checks
  whether the server needs no credentials at all. An unreachable server leaves the tab signed out
  with "Couldn't reach the server" and a Try again button. The new-game dialog checks access
  again on Play and shows the problem instead of starting the game.
- **Expired sessions.** The OAuth session refreshes its access token on demand when it is within
  30 seconds of expiry, with only one refresh in flight at a time. If the refresh fails, the
  stored user is removed, the tab signs out with a "Signed out" banner, and the request fails
  with a sign-in-expired error.
- **Wrong organization.** After the OAuth redirect, the app compares the token's (unverified)
  `organization_id` with the build's organization. On a mismatch it signs out and reports the
  wrong organization. The next attempt forces LangSmith's consent page so the user can pick
  another organization.
- **During a game.** A 401 or 403 from the Agent Server while playing shows the "Sign-in needed"
  banner described above.

## What the UCI adapter plays on failure

`libs/cli/langchain_chess_cli/uci/completion.py` turns a finished, cancelled or failed search
into `bestmove`, checking in order: a committed ply for this search; a resignation for
`illegal_moves` or any other game end (both answer `bestmove 0000` with an `info string`); a
rejected position (its error, then `0000`); then, after a cancellation or execution failure,
System 1's `fallback_move` if this search's turn left one inside the root move pool. Otherwise it
forfeits with `0000`. It never plays a random move: the module considers that worse than a loss
on time. Error text goes out one `info string` per line, so an embedded newline cannot forge a
UCI command.

## How to read a production trace against the code

- **Slicing web traffic.** Split on `run_name: "chess-web"`, tag `web` or metadata
  `surface: "web"` before comparing latency. Studio and SDK runs lack these markers and may use
  different settings. Graph run metadata also records the values actually sent
  (`reasoning_effort`, and `max_tokens` when `model_kwargs` set it) via `sent()`.
- **LLM span names.** `chat_model` names the model after the model part of its spec
  (`model_identity(model)[1]`), so gateway calls appear under the model name rather than
  `ChatOpenAI`. Output is capped at `MAX_TOKENS = 64000`, reasoning included. The cap is lowered
  to the model's own output limit, or to half of a small context window, when those are smaller,
  and a `max_tokens` in `model_kwargs` replaces it.
- **Stall retries.** Two LLM spans in one root with no feedback message between them, the first
  errored with `StreamChunkTimeoutError`, is `StallRetry`, not an illegal-reply retry.
- **System 1 span names.** Each classifier request is traced as `systemone.rank`,
  `systemone.heats` or `systemone.final`, whichever client serves it. A tournament is one heats
  span followed by one final span. A transient retry shows up as a repeated span with the same
  name.
- **Recorded cost versus traced calls.** `CallRecorder` appends a `Call` only when a response
  arrives (`on_llm_end`), and drops errored or stalled provider attempts in `on_llm_error`. The
  turn's `calls` therefore undercount attempts that LangSmith shows as errored spans. A call whose
  request carried hosted tools is marked `cost_complete: False`. System 1 calls are recorded with
  the classifier's reported token usage: Decisions calls are priced from the repository's own
  per-token Decisions rate (input tokens only), Jev through genai-prices under `typesafe`, and any
  other classifier, or a call without usage, gets `cost_usd: None`.
- **Two latencies.** `turn.latency_ms`, which is copied onto the ply, is the wall time inside
  `ChessCore.wrap_model_call` (stall waits included) plus each extension's `turn_latency_ms`
  (System 1 ranking, counted once). The extension time is added when the turn finalizes or is
  abandoned. It excludes summarization and graph overhead, so root-trace latency is higher. A
  System-1-played turn records its ranking time, and a forced turn records 0 ms.

## Code-anchored checks for each refresh

| # | Code claim (Correlated) | Source | What to look for in the sample |
|---|---|---|---|
| 1 | One run plays at most one turn. A normal LLM turn makes **one** `llm` call. System-1-played and forced turns make zero. | `core.py` `wrap_model_call`, `_parse`; `forced_move.py` | LLM spans per root. More than one means illegal-reply retries, stall retries or provider-level retries. |
| 2 | Illegal replies get up to `max_retries=3` more attempts before a resignation with reason `illegal_moves`. The budget survives resumes. | `core.py` `_parse`; `agent.py` | Roots with 2–4 LLM spans, and any resignation. Report the rejection signature only (no `MOVE:` line, empty, disallowed move), never the text. |
| 3 | `StallRetry` retries a `StreamChunkTimeoutError` once, in the same turn; a second stall fails the run. | `stall_retry.py` `StallRetry`, `stall_errors` | Errored LLM spans with that type, whether a retry follows, roots near 120 s or 240 s, errored roots after two stalls. |
| 4 | The hybrid gate plays when `threshold < 1` and the signal is at least the threshold (default 0.9, margin). | `settings.py`; `middleware.py` `_freeze` | Share of hybrid turns with no LLM span after a System 1 span. |
| 5 | A tournament (two sequential requests) needs more legal moves than the model's cap: 255 for Jev and Decisions, 16 for other classifiers. | `ranker.py` `default_max_options` | Heats and final spans. None is expected with the default Jev. |
| 6 | Transient System 1 errors: 3 attempts, 15 s client timeout, 0.5 s then 1 s backoff, about 46.5 s worst case per request. | `ranker.py` `_ask`; `clients.py` `TIMEOUT_S` | Repeated `systemone.*` spans, spans near 15 s, outliers dominated by System 1 time. |
| 7 | Ranking failure: hybrid goes `skipped` and records the elapsed time. `policy="systemone"` fails the run. | `middleware.py` `_after_ranking`, `_skipped` | Errored roots in System-1-only games. Failed System 1 spans followed by an LLM span. |
| 8 | Summarization runs only with `memory=True`, which is off by default. | `settings.py`; `agent.py`; `summarization.py` | Any `summary`-kind call. None is expected under defaults. |
| 9 | Output cap is `MAX_TOKENS = 64000`, or less where the model's limits require it. | `chat_models.py` | Calls that stop at the length limit, followed by a retry. |
| 10 | Context overflow becomes `ContextBudgetError` and a rejected effort `ReasoningEffortError`; the turn stays pending. | `errors.py` `provider_errors` | Errored roots with these exception types. |
| 11 | An empty-input resume with a frozen proposal commits without calling the model. | `useGame.ts` `retry`; `core.py` `_retry` | Roots with no LLM span that commit right after an errored root on the same game (describe the pattern only). |
| 12 | Settings failing validation fail the run before a turn opens. | `context.py` `resolve_context`; `settings.py` `resolve` | Errored roots with no child spans and a validation error type. |
| 13 | Off by default: `memory`, `with_eval`, `with_nouls`, `top_p`, `tournament_threshold`, `gate="confidence"`, `systemone_model="openai/…"` (Decisions), non-empty `model_kwargs`. | `settings.py` | Whether any sampled run enables them. |
| 14 | The UCI adapter plays System 1's `fallback_move` after a cancellation or failure, else forfeits with `0000`; never a random move. | `libs/cli/langchain_chess_cli/uci/completion.py` `complete` | Out of scope for server traces. |

## Runtime findings and opportunities

These are code-derived watch items. None has Observed evidence yet; no failing or outlier traces
could be inspected in this refresh.

1. **A stalled gateway stream is the longest single wait in a turn.** (Correlated, check 3.)
   `StallRetry` waits out a full chunk timeout and then retries once with no delay, all inside
   `ChessCore.wrap_model_call`, so the stall time lands in `turn.latency_ms` while the stalled
   attempt records no `Call`. Before raising `max_retries` or adding error types to
   `stall_errors()`, count stalled spans in outlier and error roots: extra retries multiply the
   wait, and any non-stall error added there would stop failing the turn. Keep
   `on_failure="error"`, because the pending turn's Retry depends on the error surfacing.
2. **A degraded classifier stalls hybrid turns before the LLM starts.** (Correlated, checks 6
   and 7.) With a 15 s timeout and 3 attempts, a failing System 1 can add tens of seconds. The
   elapsed time appears in `SystemOneMeta.latency_ms` and in the turn's latency. Before tuning
   `timeout_s`, `max_attempts` or the backoff, measure System 1 span time in outlier roots.
3. **Illegal-reply retries repeat the most expensive call.** (Correlated, check 2.) Before
   changing `SYSTEM_PROMPT`, `feedback_text`, `move_list` or `max_retries`, count LLM spans per
   root and classify the rejection signature. A reply truncated at the length cap needs a
   different fix from a disallowed move, and a stall retry is neither.
4. **Recorded turn cost is a lower bound.** (Correlated.) Errored and stalled provider attempts
   are not recorded, hosted-tool calls are marked incomplete, and System 1 calls from a
   classifier other than Jev or a priced Decisions model are unpriced. Use LangSmith spans to
   reconcile spend. Read the `CallRecorder` docstring about run-tree keying before changing it.
5. **The gate may act as a pruner in practice.** (Hypothesis, check 4.) If sampled hybrid turns
   almost always reach the LLM, System 1 adds latency without saving LLM calls.
6. **Summarization is unlikely to appear in production traces.** (Correlated, check 8.) It is
   opt-in and needs a model with a known input limit. For coverage, rely on `libs/chess/tests`.

## Focused tests

- `libs/chess/tests/test_contract.py`: a stalled stream is retried within the turn; a second
  stall fails the turn and Retry resumes it; only a stall is retried; without `langchain_openai`
  nothing is a stall; completed calls survive a wrapper failure; a resume calls the model again;
  overflow after a completed call is still `ContextBudgetError`.
- `libs/chess/tests/test_lifecycle.py`: overflow surfaces as `ContextBudgetError` and a rejected
  effort as `ReasoningEffortError`, both leaving the turn pending; a fresh `go` while a turn is
  pending is rejected; a new position abandons a pending turn.
- `libs/chess/tests/test_commands.py`: resigning abandons a pending turn without playing its
  saved move; a draw offer while a turn is pending is rejected.
- `libs/chess/tests/test_chat_models.py`: a model without an effort is refused one before its
  first call; output budgets stay within model limits.
- `libs/systemone/tests/test_middleware.py`: ranking time counts once across retries; a skipped
  ranking carries its elapsed time.
- `libs/systemone/tests/test_ranker.py`: `RankingFailed.elapsed_ms` is set.
- `apps/server/tests/test_clients.py`: concurrent first use makes one client pair; closing
  resets each pool.

## This pull

- **Observed:** no figures, because the raw sample was not accessible to this refresh. When a
  later refresh can read it, record here the bucket counts (error / outlier / baseline), baseline
  medians, per-kind (`llm`, `summary`, `systemone`) call counts and latency or token totals, and
  the results of the checks above. Bucket counts describe how the anomaly-weighted sample was
  built. They are not fleet rates.
