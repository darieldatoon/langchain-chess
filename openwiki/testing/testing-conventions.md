---
type: Reference
title: Testing conventions
description: How langchain-chess is tested — 100% line and branch coverage gates for Python (pytest) and JS (Vitest via Vite+), fakes instead of mocks (the testing.py helpers in each package and chess-ui's testing.ts), auth tests with injected fakes (Root props, locally signed JWTs and a fake JWKS) that need no LangSmith, Textual snapshot tests, Playwright e2e tests against a separately served UI build, and opt-in paid live tests selected with -m live.
tags: [testing, coverage, pytest, vitest, fakes, snapshots, e2e, live-tests, ci, auth]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-21T17:40:07.646Z
sources:
  - id: openwiki-source-164e2da859b5277df81c7d94
    resource: repo://.github/workflows/ci.yml
  - id: openwiki-source-e845435463a5dd656e3a8376
    resource: repo://.github/workflows/deploy-review.yml
  - id: openwiki-source-6766b7a0c14857435d2077c9
    resource: repo://.github/workflows/deploy.yml
  - id: openwiki-source-07458769070f9e24433ab7fd
    resource: repo://apps/review/tests/support/fixtures.ts
  - id: openwiki-source-1c7945f632aab9aad6118b88
    resource: repo://apps/review/vite.config.ts
  - id: openwiki-source-d6b546398e3b1c03ecb0494a
    resource: repo://apps/server/langchain_chess_server/auth.py
  - id: openwiki-source-9e73cfc78a8aeac72fc36a15
    resource: repo://apps/server/langchain_chess_server/codegen.py
  - id: openwiki-source-399df37e47710a2e15d69670
    resource: repo://apps/server/tests/conftest.py
  - id: openwiki-source-334e48da3b7e52b74bab47e6
    resource: repo://apps/server/tests/e2e/graph.py
  - id: openwiki-source-64a074f8a0917e42ea22836a
    resource: repo://apps/server/tests/e2e/test_browser.py
  - id: openwiki-source-daa789a353368f895ac8507a
    resource: repo://apps/server/tests/test_auth.py
  - id: openwiki-source-bae425afdb2f1082f5506562
    resource: repo://apps/server/tests/test_codegen.py
  - id: openwiki-source-81f430313af7099d0ab0f750
    resource: repo://apps/server/tests/test_live.py
  - id: openwiki-source-c5be26edbecc900286e62bd7
    resource: repo://apps/server/tests/test_server.py
  - id: openwiki-source-f2887a22b7d95aeb9307ea2d
    resource: repo://apps/web/src/Root.tsx
  - id: openwiki-source-ce9d87d357473b2ebfdaecec
    resource: repo://apps/web/tests/auth/check.test.ts
  - id: openwiki-source-78f5994ff398c837a6b55da7
    resource: repo://apps/web/tests/auth/config.test.ts
  - id: openwiki-source-16ba215f9b5ba6aa66f202e1
    resource: repo://apps/web/tests/auth/oauth.test.ts
  - id: openwiki-source-c3741451389bf6079436c971
    resource: repo://apps/web/tests/auth/stored.test.ts
  - id: openwiki-source-698c2e78aee276db111805ab
    resource: repo://apps/web/tests/auth/useSession.test.tsx
  - id: openwiki-source-a06d35dc7d18008ca7875af5
    resource: repo://apps/web/tests/Root.test.tsx
  - id: openwiki-source-af065fe99821f520742e70e5
    resource: repo://apps/web/tests/support/fakeStream.ts
  - id: openwiki-source-0f3cd019710b6ba7315199c5
    resource: repo://apps/web/tests/useGame.test.tsx
  - id: openwiki-source-03f6dd3375679341910a29c1
    resource: repo://apps/web/vite.config.ts
  - id: openwiki-source-5fd879e8b1a9ca380f062f2d
    resource: repo://conftest.py
  - id: openwiki-source-143e329ba5c6f68af1b676a6
    resource: repo://evals/langchain_chess_evals/testing.py
  - id: openwiki-source-4cff47e1292e04993d94f67a
    resource: repo://evals/reports/package.json
  - id: openwiki-source-5d909643368e97ce9239fcfe
    resource: repo://evals/reports/tests/reports.test.tsx
  - id: openwiki-source-76ed9a1372a8936bd08644d4
    resource: repo://evals/reports/tests/support/setup.ts
  - id: openwiki-source-dc29007e2bbdecb77bf7f8af
    resource: repo://evals/reports/vite.config.ts
  - id: openwiki-source-2816804eb4215599f6396d2b
    resource: repo://evals/tests/positions/test_build.py
  - id: openwiki-source-28e043ed18e09c595aeab9f7
    resource: repo://evals/tests/positions/test_upload.py
  - id: openwiki-source-aeb0c61883b5c56bcd42135d
    resource: repo://evals/tests/test_live.py
  - id: openwiki-source-72b816a72bb5f72d95b334ea
    resource: repo://lefthook.yml
  - id: openwiki-source-b36b52c3e2cc25a41eacaf9f
    resource: repo://libs/chess/langchain_chess/testing.py
  - id: openwiki-source-9fd6de78afb8a97ae8a30846
    resource: repo://libs/chess/tests/conftest.py
  - id: openwiki-source-0e765661dbe790771bc7b7a1
    resource: repo://libs/chess/tests/test_live.py
  - id: openwiki-source-6eea8483a27fbf889dd46261
    resource: repo://libs/cli/tests/test_tui_snapshots.py
  - id: openwiki-source-72d5ee0f4a05756cc393e27b
    resource: repo://libs/systemone/langchain_chess_systemone/testing.py
  - id: openwiki-source-72b5d686f860ea86c8592080
    resource: repo://mise.toml
  - id: openwiki-source-0c21b06ab993756e943b973e
    resource: repo://packages/chess-ui/package.json
  - id: openwiki-source-96d15f5a9c62065f100fece3
    resource: repo://packages/chess-ui/src/testing.ts
  - id: openwiki-source-5cc3137b949cc2a1d76ac6fe
    resource: repo://packages/chess-ui/vite.config.ts
  - id: openwiki-source-05ccef8d4cf1698187f20464
    resource: repo://pyproject.toml
  - id: openwiki-source-5e1b077422a94ae165e88e4e
    resource: repo://vite.config.ts
generated: { by: "openwiki/0.9.0", at: "2026-12-21T17:40:07.646Z" }
---

# Testing conventions

The repository has one rule for tests: **every package is held at 100% coverage, and tests use real objects or hand-written fakes rather than mocks**. Beyond the default suite there are three opt-in tiers: a browser e2e suite, a set of **live tests that call real paid services (opt-in with `-m live`, they cost money)**, and a UCI smoke match.

```mermaid
flowchart TD
  Dev["developer"] --> Push["git push: lefthook pre-push"]
  Push --> T["mise run test"]
  T --> Py["test:python: pytest -n auto, 100% cov"]
  T --> Web["test:web: vp run -r test, 100% cov"]
  PR["pull request or deploy workflow_call"] --> CI["ci.yml jobs"]
  CI --> Py
  CI --> Web
  CI --> E2E["test:e2e: pytest -m e2e, builds UI itself"]
  Manual["manual only"] --> Live["test:live: pytest -m live, costs money"]
  Manual --> Uci["test:uci: fastchess smoke match"]
```

The default suites run on every push and PR; e2e runs in CI; live and UCI tests run only when someone asks for them.

## Commands

| Task | What it runs |
| --- | --- |
| `mise run test` | `test:python` and `test:web` |
| `mise run test:python` | `uv run --all-packages pytest -q -n auto` (100% gate) |
| `mise run test:web` | `pnpm exec vp run -r test` — every JS package's `vp test --run --coverage` |
| `mise run test:e2e` | `pytest -m e2e --no-cov -q` (the test builds the web UI itself) |
| `mise run test:live` | `pytest -m live --no-cov -q` with `--env-file .env` — **costs a few cents** |
| `mise run test:uci` | a two-game fastchess match of System 1-only `lcchess uci` |

xdist parallelism (`-n auto`) lives in the mise task, not in pytest `addopts`, so a bare `pytest` stays serial for `-k`, `--pdb` and `--snapshot-update`.

See [Local development](../operations/local-development.md) for toolchain setup and [Quickstart](../quickstart.md) for the first run.

## Python: pytest and the coverage gate

The root `pyproject.toml` configures one pytest run over every workspace member's tests (`libs/chess`, `libs/systemone`, `libs/cli`, `apps/server`, `evals`):

- `addopts` deselects live and e2e tests by default (`-m "not live and not e2e"`) and declares both markers.
- `--import-mode=importlib`, `asyncio_mode = "auto"`.
- Coverage is measured for the five import packages (`langchain_chess`, `langchain_chess_systemone`, `langchain_chess_cli`, `langchain_chess_server`, `langchain_chess_evals`), with branch coverage on and `--cov-fail-under=100`. Only `if TYPE_CHECKING:`, `@overload` and `if __name__ == "__main__":` are excluded.

The repo-root `conftest.py` is shared by every package's tests. It forces plain Typer output (`_TYPER_FORCE_DISABLE_TERMINAL=1`, `TERMINAL_WIDTH=200`) before any test import, so help-text assertions do not change under GitHub Actions, and it sets `LANGSMITH_TRACING=false` unless the marker expression selects live tests — no remote tracing from the default suite.

Package-level fixtures worth knowing:

- `libs/chess/tests/conftest.py` — the `run` fixture is parametrized over sync and async, so agent tests exercise both `invoke` and `ainvoke`; `make_agent` defaults to an `InMemorySaver` checkpointer.
- `apps/server/tests/conftest.py` — `env` clears the gateway variables, `LC_GATEWAY_KEY` and the sign-in policy variables (`OAUTH_CLIENT_ID`, `ALLOWED_ORGANIZATION_ID`), chdirs to `tmp_path` (isolating tests from the repo `.env`) and sets known-good fake gateway settings (`lsv2_test` keys). The session-scoped `langgraph_dev` fixture returns a factory that starts a real `langgraph dev --no-browser --no-reload` on a free port from a work directory, using a copy of `langgraph.json` whose graph, `http.app` and `auth.path` specs are made absolute (optionally replacing the env file, process environment and graph specs). Running from a temp directory keeps the server's local `.langgraph_api/` state out of a developer's own dev server. It polls `/ok` for up to 90 s, fails with the server log if the process exits or never comes up, and on exit terminates the server, killing it after 15 s.

`apps/server/tests/test_server.py` uses that fixture in the *default* suite: with fake gateway keys, tracing off and `LANGSMITH_`/`LANGCHAIN_`/`TYPESAFE_`/`LC_` variables stripped, it checks that paused runs read back with the same `next`/setup and graph topology (via run config or assistant context), that versioned partial overrides resolve on unversioned assistants, and that a hybrid run without System 1 keys errors before writing state. `test_codegen` compares every file `codegen.files()` produces with the committed `packages/chess-ui/src/generated` files byte for byte, and tells you to run `mise run generate:settings` when one is stale.

## JS: Vitest via Vite+

Each JS package (`apps/web`, `apps/review`, `packages/chess-ui`, `evals/reports`) has a `test` script `vp test --run --coverage` and a `test` block in its own `vite.config.ts`: jsdom, v8 coverage over `src/**`, and thresholds of 100% for lines, functions, branches and statements (for the web app, in `apps/web/vite.config.ts`). The repo-root `vite.config.ts` holds only `lint` and `fmt`, because Vite+ ignores those blocks in nested configs; its fmt ignores include the generated chess-ui settings files that `test_codegen` compares byte for byte.

Details that matter when changing these configs:

- `apps/web/vite.config.ts` reads its build output directory from `OUT_DIR` (default `dist`) and its base path from `BASE_PATH`; the e2e suite uses `OUT_DIR` to build into a temp directory.
- `apps/review` writes coverage to `../../node_modules/.coverage/review`, outside the app, because `langsmith apps push` uploads the directory without reading `.gitignore`.
- `evals/reports` excludes its one-off report pages (`src/experiments/**`) from the coverage gate. Instead `tests/reports.test.tsx` globs every report, asserts at least one exists, and checks each renders with a truthy `title` and at least one heading (with a 30 s timeout, since a full report can take 4–6 s on a CI runner). Under test the `@report` alias points at `tests/support/FixtureReport.tsx`.
- The shared setup file adds jest-dom matchers, polyfills layout and media APIs jsdom lacks (`matchMedia`, `scrollIntoView`, pointer capture, `ResizeObserver`, `requestAnimationFrame`), and runs cleanup and clears `localStorage` after each test.

## Fakes over mocks

Each package ships its own fakes in a non-runtime module, so tests in other packages can import them.

**`langchain_chess.testing`** (`libs/chess`)

- `ScriptedModel` — a real `BaseChatModel` that replies from a script of strings, callables (messages → text) or exceptions (raised). It records every request, reports itself as `provider`/`model` so the call recorder prices it like a real model, and raises `AssertionError` when the script runs out.
- `human()` and `position()` build agent inputs; `topology()` returns an agent's nodes, edges and state channels, used to check the graph the server describes matches the graph that ran.
- `fake_engine()` writes an executable deterministic UCI engine ("FakeFish 1") run by the current Python interpreter. It ranks moves by mate-in-one, then material, then UCI order, supports MultiPV, and with `quits=False` ignores `quit` to simulate a hung engine.

**`langchain_chess_systemone.testing`** (`libs/systemone`)

- `FakeRanker` returns scripted `MoveDistribution`s or raises scripted errors (from a sequence or a callable over the request), recording every `RankRequest`. `distribution()` and `failed()` build the values it returns.
- `FakeTypeSafeClient` stands in for `TypeSafeClassifier`. By default (`capped=True`, model `other/ranker`, a classifier the ranker does not know) it enforces a capped classifier's limits — 2 to 16 options per `Choice` and at most 32 questions per request — by raising a 422 `TypeSafeAPIError`. Answers default to `by_option_order` (earlier options score higher). It also records requests and run names, can raise queued errors, and reports token usage only when `input_tokens` is set, so tests can model a classifier that reports no usage.

**`langchain_chess_evals.testing`** (`evals`)

- `fake_analysis`, `FakePool` (stand-in for `EnginePool`), `FakeFetch` (in-memory URL fetcher) and `FakeDatasetClient` (the slice of `langsmith.Client` that uploads and experiments use, in memory). The evals tests use these instead of Stockfish, Lichess and LangSmith. See [System 1 evals](../workflows/system-one-evals.md).

**`@langchain-chess/chess-ui/testing`** (`packages/chess-ui/src/testing.ts`)

- Exported as the package's `./testing` entry: overridable factories `call`, `turn`, `ply`, `systemOne` and `live` (a System 1 live result handing a shortlist to the LLM), plus the `E4_E5` fixture game (1. e4 by the human, e5 by System 1, with its turn) and the `AFTER_E4` FEN.
- The review app's `tests/support/fixtures.ts` builds on these: a Scholar's-mate game state, a Stockfish review, gradings, game list entries, version-2 (header plus parts) reviews, and review, part and status feedback, all from overridable factories.
- The web app's `tests/support/fakeStream.ts` replaces `@langchain/react`'s `useStream` via `vi.mock` with a mutable fake. Its state includes `values`, `messages`, `isLoading`, `isThreadLoading`, `error` and a `hydrationPromise` (which, like the 2.x hook's, never rejects; a failed load sets `error`). It supports per-thread overrides (so a test can keep two games apart), late-bound `submit` and `hydrate` mocks (a test can swap them without re-rendering), a log of every option set passed to the hook (`lastOptions`, `optionsLog`), and `resetFake` for cleanup. Each test file installs it with `vi.mock`, so the mock is hoisted.

## Testing auth without LangSmith

"Sign in with LangSmith" (see [LangSmith sign-in](../integrations/langsmith-sign-in.md)) is tested end to end in the default suite without any LangSmith account, network call or real token. Both sides are written so their outside dependencies can be injected.

**Server (`apps/server/tests/test_auth.py`).** The auth handler's logic, `user_for(authorization, policy, signing_key)`, takes the `AccessPolicy` and a signing-key lookup as arguments. The tests generate throwaway Ed25519 keys, sign EdDSA JWTs locally with LangSmith's issuer and audience, and pass a lookup that returns the test key's public key. They cover:

- a member of the configured app and organization gets in as `{"identity": sub}`, with a case-insensitive, whitespace-tolerant `Bearer` scheme;
- a missing or non-bearer header, and tokens with the wrong signature, expired, the wrong audience or issuer, no `sub`, or garbage, are all **401**;
- a verified token from another app or organization is **403** with the reason;
- an `AccessPolicy` with either field unset refuses every token, and `policy_of` reads (and trims) `OAUTH_CLIENT_ID` / `ALLOWED_ORGANIZATION_ID` via the `env` fixture.

The registered `authenticate` handler is tested by setting the policy variables, clearing the cached `_policy`, and swapping the cached `_jwks` client for a hand-written `FakeJwks` whose `get_signing_key_from_jwt` returns the test key as a `PyJWK` and records the token it was asked about. Only `test_keys_come_from_langsmith` touches the real `PyJWKClient`, and only to check its URI is LangSmith's JWKS URL (it fetches nothing).

**Web (`apps/web/tests/Root.test.tsx`, `apps/web/tests/auth/`).** `Root` takes its dependencies as props — documented as "injectable so tests need no LangSmith" and "no server": `config` (the build's OAuth app config), `signIn` (the `makeSignIn` factory), `check` (the server access check), and `tab`/`local` storages. Root tests pass a misconfigured config to see the error banner, a `check` that answers `ok` or `missing` to drive the session state machine, and a spy-wrapped real `makeSignIn` to confirm the OAuth button appears only when an app is configured; `App` is replaced with a stub so only the sign-in flow is exercised. When no `check` is injected, the test stubs global `fetch` and asserts the default check POSTs to `/assistants/search`.

The `tests/auth/` suite follows the same pattern one level down:

- `oauth.test.ts` drives `langsmithSignIn` with a fake `oidc-client-ts` manager (`getUser`, `signinSilent`, `signinRedirectCallback`, `revokeTokens`, …) and unsigned fake access tokens whose payload names an `organization_id` (the client only reads the org; the server verifies signatures). It covers resume, wrong-organization sign-outs, a single redirect callback for concurrent resumes, token refresh deduplication and expiry, and sign-out racing a refresh.
- `useSession.test.tsx` gives `useSession` a fake `makeSignIn` whose `LangSmithSignIn` returns scripted `Resumed` values, plus an injected `check`, and asserts states (`checking`, `signed-in`, `signed-out` with a problem), API-key storage in the tab only, and the remembered account.
- `check.test.ts` passes a fake fetcher to `checkAccess`; `SignIn.test.tsx` renders the form with a stub `LangSmithSignIn` and `checkKey`; `config.test.ts` passes an explicit env object to `langsmithAppConfig`; `stored.test.ts` uses jsdom storages and a `broken` storage that throws `SecurityError`.

## Snapshot tests (Textual TUI)

`libs/cli/tests/test_tui_snapshots.py` uses `pytest-textual-snapshot`'s `snap_compare`. Board-only cases cover three terminal sizes, a selected piece showing its moves, Black's view with the cursor, and the promotion dialog. Full-app cases run a hybrid game built from a `ScriptedModel` and a `FakeRanker` (System 1 hands e4's reply to the LLM, then plays Nf3's reply alone) and cover the game screen, the light theme on a narrow terminal, stepping back, game over after resigning, the new-game screen, a stopped turn offering retry, advanced settings with an invalid field, and short and narrow terminals. `perf_counter` is stubbed so measured latencies are stable on slow runners.

After a deliberate change, `pytest --snapshot-update` rewrites the SVGs under `__snapshots__/`; look at them before accepting. When the Python CI job fails, it uploads `snapshot_report.html` as an artifact.

## Browser e2e tests

`apps/server/tests/e2e/test_browser.py` is marked `e2e` and runs via `mise run test:e2e` (it needs pnpm and Chromium). It sets up two module-scoped fixtures:

1. **`server`** boots `langgraph dev` offline through the `langgraph_dev` fixture, with an env file holding only fake gateway keys and tracing off, a process environment stripped of `LANGSMITH_`/`LANGCHAIN_`/`TYPESAFE_`/`LC_` variables, and a replacement `chess` graph (`e2e/graph.py`): the server's own graph with a `ScriptedModel` that echoes the prompt it was shown plus a legal move, and a `FakeRanker` that ranks options in order.
2. **`site`** builds the web UI with `pnpm --dir apps/web exec vp build` into a temp directory, passing `VITE_API_URL` (the server's URL) and `OUT_DIR` (with any other `VITE_` variables removed), fails the test with the build output if the build fails, and serves the result from a separate `127.0.0.1` origin with a threaded static HTTP server — the way GitHub Pages serves the real UI against a separate API.

```mermaid
sequenceDiagram
  participant T as test_browser.py
  participant S as langgraph dev (fake model)
  participant B as vp build (VITE_API_URL, OUT_DIR)
  participant H as static server (other origin)
  participant P as Playwright Chromium
  T->>S: langgraph_dev(workdir, env_file, environ, graphs)
  T->>B: build UI against server URL into temp dir
  T->>H: serve temp dir
  P->>H: load page
  P->>S: API calls (cross-origin)
  T->>S: langgraph_sdk get_state to assert stored values
```

Playwright drives Chromium in desktop and phone (portrait, small, landscape) contexts, with the site as `base_url`; assertions read back thread state through the LangGraph SDK. The core test fills the setup form and asserts the stored setup, the prompt the agent saw, and the System 1 shortlist size match the chosen settings. Others check phone layouts (no sideways scrolling, controls in the viewport, 44 px tap targets), tap and drag moves, the reply card, promotion on a flipped board and on a small phone, resignation, games from a FEN where the agent moves first, and that a first move whose response was dropped is played only once.

Sign-in is exercised without LangSmith: one test routes `**/assistants/search` to a 401 in Playwright and expects the New game dialog to show "Sign-in needed", and the Settings dialog test, which opens Settings from the More menu, expects "This server needs no sign-in." against the e2e server. Pressing Done in that test brings back the New game dialog.

## Live tests: opt-in, and they cost money

Tests marked `live` are deselected by default. They are selected only with `-m live`, normally through `mise run test:live` (`pytest -m live --no-cov` with `.env`). They call the real LLM Gateway and other real services, and **each run costs money** (a few cents). Neither the pre-push hook nor CI runs them.

- `libs/chess/tests/test_live.py` plays and prices a few Opus moves.
- `apps/server/tests/test_live.py` starts a real `langgraph dev` with the shared fixture and the repo's own `.env`. It checks that the custom HTTP app is mounted (`/model-facts?model=kimi-k3` answers `max_input_tokens: null`, `takes_effort: true`), a System 1 chat game with an idempotent resend and an illegal-move error, that assistant context reaches the factory through `runtime` with no run config, and that LLM calls are priced (threshold 1.0, default model `baseten:zai-org/GLM-5.3-Flash`).
- `evals/tests/test_live.py` runs the System 1 eval target with a real `GatewayRanker("typesafe/jev-latest")` on the starting position (all 20 legal moves ranked, no tournament), and verifies LangSmith enforces the positions dataset schemas using a throwaway dataset it deletes afterwards.

## UCI smoke match

`mise run test:uci` runs, inside the gitignored `.uci-match/`, a two-game fastchess match between `lcchess uci --policy systemone --seed 1` and `--seed 2` (3 s per move, 60-move cap). It passes only if both games have a result and no termination other than `normal` or `adjudication`. It uses `.env`, so it makes real System 1 calls.

## Hooks and CI

The lefthook pre-push hook runs `mise run test`; pre-commit stays on staged files (format, lint, type check, secret scan). `.github/workflows/ci.yml` runs on pull requests (ignoring Markdown, `plans/**` and `openwiki/**`) and is called via `workflow_call` by the deploy workflows, so a deploy is gated on the same checks for its ref. It has three jobs:

- **python** — `check:python`, `test:python`, and the snapshot report artifact on failure.
- **web** — `check:web`, `test:web`, and `review:size` (the review app's upload budget).
- **e2e** — installs Playwright Chromium and runs `test:e2e`.

CI does not run live tests or the UCI smoke match.
