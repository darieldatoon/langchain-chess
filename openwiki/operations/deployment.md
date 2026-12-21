---
type: operations guide
title: Deployment and image build
description: How CI gates merges and how four workflows ship from main — deploy.yml (Agent Server image for the langchain-chess agent's production environment, no UI), pages.yml (web UI to GitHub Pages, skipped until VITE_API_URL is set), deploy-review.yml (review app) and deploy-grader.yml (grader sandbox snapshot) — with a tip SHA resolved inside a queued concurrency lock, on.push path filters, and a superseded check. Also how langgraph.json builds the image from the uv workspace, why dockerfile_lines lists member pyproject.toml files while workspace sources live only in the root pyproject.toml, and why evals changes never redeploy anything.
tags: [deployment, ci, docker, langgraph, uv-workspace, github-actions, github-pages, oauth]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-21T17:40:07.646Z
sources:
  - id: openwiki-source-715dace563ef484b6e8bd1e2
    resource: repo://.dockerignore
  - id: openwiki-source-a498d12b0fe420504dc2f1dd
    resource: repo://.github/actions/setup/action.yml
  - id: openwiki-source-164e2da859b5277df81c7d94
    resource: repo://.github/workflows/ci.yml
  - id: openwiki-source-1367020fc794d7846ab57adc
    resource: repo://.github/workflows/deploy-grader.yml
  - id: openwiki-source-e845435463a5dd656e3a8376
    resource: repo://.github/workflows/deploy-review.yml
  - id: openwiki-source-6766b7a0c14857435d2077c9
    resource: repo://.github/workflows/deploy.yml
  - id: openwiki-source-5f219f204b3e870beec929d9
    resource: repo://.github/workflows/pages.yml
  - id: openwiki-source-b9886f4aee6bc16bdaea61ff
    resource: repo://apps/server/langchain_chess_server/app.py
  - id: openwiki-source-d6b546398e3b1c03ecb0494a
    resource: repo://apps/server/langchain_chess_server/auth.py
  - id: openwiki-source-c9b903d37e22daedc4499a4b
    resource: repo://apps/server/langchain_chess_server/graph.py
  - id: openwiki-source-e3b0d2af80ee0702b2be4a6b
    resource: repo://apps/server/langchain_chess_server/settings.py
  - id: openwiki-source-f5485618fdea35eba238fd7b
    resource: repo://apps/server/pyproject.toml
  - id: openwiki-source-af9ed044b3462b6126b95a6e
    resource: repo://apps/server/README.md
  - id: openwiki-source-64a074f8a0917e42ea22836a
    resource: repo://apps/server/tests/e2e/test_browser.py
  - id: openwiki-source-0c7af728d91c2bdeaf4f3679
    resource: repo://apps/server/tests/test_app.py
  - id: openwiki-source-db33746522a03b766fdba194
    resource: repo://apps/web/README.md
  - id: openwiki-source-fe293e29941663c7d6f751f0
    resource: repo://apps/web/src/auth/config.ts
  - id: openwiki-source-3cb426dd15d324cb1ef8679d
    resource: repo://apps/web/src/settings.ts
  - id: openwiki-source-03f6dd3375679341910a29c1
    resource: repo://apps/web/vite.config.ts
  - id: openwiki-source-500a1f2f2d50bab24bed66be
    resource: repo://docker/grader.Dockerfile
  - id: openwiki-source-c5b4e34d336b7c9431470f11
    resource: repo://evals/pyproject.toml
  - id: openwiki-source-5bbba7b2a8ea8360ff233d63
    resource: repo://langgraph.json
  - id: openwiki-source-72b5d686f860ea86c8592080
    resource: repo://mise.toml
  - id: openwiki-source-05ccef8d4cf1698187f20464
    resource: repo://pyproject.toml
  - id: openwiki-source-16c9339952149eb7f9ab1b1a
    resource: repo://scripts/agent-tags.sh
  - id: openwiki-source-27a918e9e11693d5de03d421
    resource: repo://scripts/grader-snapshot.py
  - id: openwiki-source-5d3885b801ad37ac84a9169b
    resource: repo://scripts/superseded.sh
generated: { by: "openwiki/0.9.0", at: "2026-12-21T17:40:07.646Z" }
---

# Deployment and the image build

The repository deploys four things. Each has its own workflow:

- **agent**: the LangGraph Agent Server image for the `langchain-chess` agent's `production` environment on LangSmith Deployments. It serves the `chess` graph and one small custom JSON route, `/model-facts`. It is deployed by `.github/workflows/deploy.yml`. The image carries **no** web UI.
- **pages**: the web UI (`apps/web`), published as a static site to GitHub Pages by `.github/workflows/pages.yml`. It talks to the deployed agent across origins.
- **review**: the `apps/review` LangSmith custom app. It is published by `.github/workflows/deploy-review.yml`.
- **grader**: the `langchain-chess-grader` LangSmith sandbox snapshot (Stockfish plus `lcchess`) that runs behind the review app's Analyze button. It is built by `.github/workflows/deploy-grader.yml`.

The agent and the UI are two independent deploys: neither workflow builds or waits for the other, and they watch disjoint source paths. All four workflows run on pushes to `main`, and all four deploy only after the same checks that pull requests run (`.github/workflows/ci.yml`). The `evals` workspace member is never deployed: it is checked and tested by CI, but no deploy workflow watches its paths (see [path filters](#triggers-and-path-filters)).

This page covers the image build inputs, the workflows, and how to check a build locally. For the package layout see [package map](../architecture/package-map.md). For the web UI see [web frontends](../architecture/web-frontends.md). For the server's graph and HTTP app see [Agent Server integration](../integrations/agent-server.md). For the sign-in variables see [LangSmith sign-in](../integrations/langsmith-sign-in.md). For local dev servers and tasks see [local development](local-development.md).

## Image build: `langgraph.json`

`langgraph.json` is the build spec that `langgraph build` and `langgraph deploy` read:

- `python_version: "3.14"`, `image_distro: "wolfi"`. (The workspace packages still declare `requires-python = ">=3.13"`, and ruff and ty target 3.13, so the image runs a newer interpreter than the code's floor.)
- `source: { kind: "uv", root: ".", package: "langchain-chess-server" }`. The image is built from the uv workspace and its `uv.lock`, not from a requirements list. The package installed as the app is the `apps/server` distribution.
- `graphs.chess` points at `./apps/server/langchain_chess_server/graph.py:make_graph`, `auth.path` at `./apps/server/langchain_chess_server/auth.py:auth` (with `allow_langsmith_api_keys: true`), and `http.app` at `./apps/server/langchain_chess_server/app.py:app`. With that flag, requests without an `Authorization` header go to LangSmith's own API-key check, while Bearer tokens reach `auth.py`, which verifies them against LangSmith's JWKS and admits only tokens issued to the configured OAuth client for a member of the allowed organization. The same module then limits each player to the threads whose `metadata.owner` names them (see [LangSmith sign-in](../integrations/langsmith-sign-in.md) and [Agent Server integration](../integrations/agent-server.md)).
- `env: ".env"`. The agent deploy job writes this file (see below).

### Why `dockerfile_lines` copies member `pyproject.toml` files

langgraph-cli copies only the root `pyproject.toml` into `/tmp/uv_export/project` before it runs `uv export`. (`apps/server/README.md` names langgraph-cli 0.5.2 as the version with this behaviour, which is also the version the root dev group pins as `langgraph-cli[inmem]==0.5.2`.) The root is a *virtual* workspace with no package of its own. Its `[tool.uv.workspace] members` list is `libs/chess`, `libs/systemone`, `libs/cli`, `apps/server` and `evals`, so the export needs member manifests to resolve the workspace. `dockerfile_lines` fills the gap with one `ADD <member>/pyproject.toml /tmp/uv_export/project/<member>/pyproject.toml` line per member. `apps/server/README.md` records this workaround and says to keep the list in step with the workspace members.

**Current state:** `dockerfile_lines` has `ADD` lines for `libs/chess`, `libs/systemone`, `libs/cli` and `apps/server`, but **not** for `evals`, which was added to the workspace members later. The README's rule says the list should match the members. The repository does not show whether `uv export` tolerates the missing `evals` manifest. If you touch the workspace or `langgraph.json`, run a local smoke build (see below) to confirm the image still builds, and add `ADD evals/pyproject.toml …` if it does not. `libs/cli` is copied even though the server does not depend on it. This is also why the agent path filter watches `libs/cli/pyproject.toml` (only that file, not the rest of `libs/cli`).

The members are listed by name rather than with a glob. A glob over `apps/` would pick up `apps/web`, which has no `pyproject.toml`.

### Why workspace sources live only in the root `pyproject.toml`

The root `[tool.uv.sources]` marks all five distributions (`langchain-chess`, `langchain-chess-systemone`, `langchain-chess-cli`, `langchain-chess-server`, `langchain-chess-evals`) as `{ workspace = true }`. The member manifests declare plain dependencies (for example, `apps/server/pyproject.toml` depends on `langchain-chess` and `langchain-chess-systemone`, and so does `evals/pyproject.toml`) and have no `[tool.uv.sources]` of their own. According to `apps/server/README.md`, each member is installed on its own inside the image, and a member-level `workspace = true` source fails there. Keep new workspace sources in the root file. The same root sources also let `uvx --from git+…#subdirectory=libs/cli` resolve the unpublished sibling packages from the same commit.

### Build context: `.dockerignore`

`.dockerignore` limits the context to what the image needs: the uv workspace (`libs/`, `apps/server/`, the lockfile). Its header comment says exactly that. It excludes:

- `.git/`, virtualenvs, `node_modules`, caches and coverage output, `.langgraph_api/`, `.uci-match/`, `.DS_Store`.
- `**/tests/`, `plans/`, `docs/`, `.github/`.
- The JS sources `apps/web/`, `apps/review/` and `packages/`, so nothing of the UI reaches the image.
- Secrets and key material: `.env`, `.env.*` except `.env.example`, `*.pem`, `*.key`, `*.crt`, `credentials.json`.

It does not exclude `evals/` or `docker/`, so the evals sources (minus their tests) are part of the build context even though the server does not use them.

## The server app at deploy time

`app.py` builds its FastAPI app through `create_app()` (title `langchain-chess`, with the docs, ReDoc and OpenAPI routes switched off). It registers a single route, `GET /model-facts?model=<spec>`, which returns `max_input_tokens` (from `model_limit`, or `null` for an unknown model) and `takes_effort` for that model; a request without `model` is a 422. The Pages-hosted UI calls it when the new-game dialog opens or the model changes. There is no static mount and no `/ui` route: GitHub Pages hosts the UI. The module docstring warns that custom routes shadow the Agent Server's own, so new ones must avoid its paths (`/threads`, `/runs`, `/assistants`, `/store`, `/ui`, `/ok`, …). The app also installs the `MarkStudioRequests` middleware, and the docstring notes that this app's middleware wraps the Agent Server's routes too; it is how `auth.py` tells Studio's requests (`x-auth-scheme: langsmith`) from players' clients.

The app's lifespan closes both shared graph client pools (`POOL` and `DECISIONS_POOL`) on shutdown; the Agent Server merges this lifespan with its own. `apps/server/tests/test_app.py` covers the `/model-facts` route (a known model, a model that takes no effort, an unknown model, a missing parameter) and checks that shutdown closes the clients of the graph module as langgraph loads it by path.

### `mise run deploy`

The task builds and pushes the image only; it never builds the UI:

```toml
[tasks.deploy]
run = "uv run --all-packages langgraph deploy --no-remote --agent-id langchain-chess --agent-environment production --agent-server-type dev"
```

`--no-remote` builds the image locally (on the CI runner, or on your machine, which needs Docker with buildx) from the `.dockerignore`d context and then pushes it to the `langchain-chess` agent's `production` environment. The task's comment says the UI ships separately to GitHub Pages, and to deploy from CI, because `langgraph deploy` sends `.env` as the deployment's secrets and a local `.env` names the local environment.

## Deploy workflows

`deploy.yml` (agent), `pages.yml` (web UI), `deploy-review.yml` (review) and `deploy-grader.yml` (grader) have the same structure: a trigger with path filters, a workflow-level queued concurrency lock, a `tip` job, a call to `ci.yml`, and a deploy job that checks it has not been superseded.

```mermaid
flowchart TD
  Push["push to main touching a filtered path"] --> Lock["concurrency group, queue max"]
  Dispatch["workflow_dispatch from main"] --> Lock
  Lock --> Tip["tip job: resolve current main SHA"]
  Tip --> CI["ci.yml via workflow_call at that SHA"]
  CI --> Deploy["deploy job: checkout same SHA"]
  Deploy --> Check["superseded.sh: newer main changed this target?"]
  Check -->|"no"| Ship["agent: .env, mise run deploy, agent:tag / pages: vp build, deploy-pages / review: apps push / grader: grader-snapshot.py"]
  Check -->|"yes"| Newer{"newer non-cancelled run of this workflow?"}
  Newer -->|"yes"| Skip["notice, skip the deploy step"]
  Newer -->|"no"| Fail["fail: re-run all jobs"]
```

*One deploy workflow run: queued lock, tip SHA, shared CI gate, superseded check, then the target-specific deploy.*

### Triggers and path filters

Each workflow runs on `push` to `main` filtered by `on.push.paths`, and on `workflow_dispatch` (no inputs). A manual dispatch ignores the path filters, so it is the way to retry a failed deploy that no later push would redo (and, for Pages, to republish after changing `VITE_API_URL`). Every job is conditioned on `github.ref == 'refs/heads/main'` (via `tip`), so a dispatch from another branch skips.

- **agent** (`deploy.yml`): `libs/chess/**`, `libs/systemone/**`, `libs/cli/pyproject.toml`, `apps/server/**`, `uv.lock`, `pyproject.toml`, `.python-version`, `langgraph.json`, `.dockerignore`, `scripts/agent-tags.sh`, the common set below, and `.github/workflows/deploy.yml`. It does not watch `apps/web/**`, `packages/chess-ui/**` or the JS shared files, since the UI is not in the image.
- **pages** (`pages.yml`): `apps/web/**`, `packages/chess-ui/**`, the JS shared set (`pnpm-lock.yaml`, `pnpm-workspace.yaml`, `package.json`, `vite.config.ts`, `tsconfig.json`), the common set, and `.github/workflows/pages.yml`.
- **review** (`deploy-review.yml`): `apps/review/**`, `packages/chess-ui/**`, the JS shared set, the common set, and `.github/workflows/deploy-review.yml`.
- **grader** (`deploy-grader.yml`): `libs/chess/**`, `libs/systemone/**`, `libs/cli/**` (all of it, because `lcchess grade` runs from it), `uv.lock`, `pyproject.toml`, `.python-version`, `docker/grader.Dockerfile`, `scripts/grader-snapshot.py`, the common set, and `.github/workflows/deploy-grader.yml`.
- **common** (in all four): `mise.toml`, `mise.lock`, `.github/actions/setup/**`, `.github/workflows/ci.yml`, `scripts/superseded.sh`.

**`evals` never triggers a deploy.** None of the four filters lists `evals/**`, so a change confined to `evals/` (code, datasets, experiments or `evals/reports`) runs CI on its pull request but does not redeploy the agent, UI, review app or grader. Only changes to shared root files such as `pyproject.toml` or `uv.lock` (for example, adding an evals dependency) trigger the agent and grader workflows. This is intended, since nothing deployed imports `langchain_chess_evals`. (The positions dataset's LangSmith renderer, `render.html`, is built from `apps/web` and published by Pages, so it follows the Pages filter, not `evals/`.) If a deployable ever starts depending on `evals`, add its paths to that workflow's filter.

A path missing from a filter causes a silent stale deploy. The workflow comments say to over-include rather than under-include when a deployable gains a dependency.

### Concurrency queue and the tip SHA

Concurrency is set per workflow, so the whole run, CI included, holds the lock and deploys go out in push order. The groups are `deploy-agent-${{ github.ref }}`, `pages-${{ github.ref }}`, `deploy-review-${{ github.ref }}` and `deploy-grader-${{ github.ref }}`, with `queue: max`: a newer arrival waits its turn and never cancels a pending deploy. The group is per ref so that a branch dispatch, which skips anyway, cannot displace a pending `main` run. The workflow comments note that a newer run replacing a pending older one is acceptable only because every run of a workflow deploys the same target. That is why each target has its own workflow and group.

The first job, `tip`, runs inside the lock and asks the GitHub API for the current `main` commit (`gh api repos/$GITHUB_REPOSITORY/commits/main`). It does not use the pushed `GITHUB_SHA`. It passes that SHA to `ci.yml` as the `ref` input and to the deploy job's checkout. So a retried or long-queued older run still ships `main` as it is now, and what deploys is exactly the commit that passed CI.

### CI gate

The `ci` job calls `./.github/workflows/ci.yml` as a reusable workflow with `ref` set to the tip SHA, and the deploy job `needs` both `tip` and `ci`. Merges therefore deploy only behind the same checks that pull requests run.

### Superseded check

Re-running only the deploy job in the Actions UI reuses the earlier `tip` output and CI result, while `main` may have moved. Before deploying, each deploy job fetches the current `main` and runs `scripts/superseded.sh <workflow file> <tested sha> <main sha>`. The script reads the workflow's `on.push.paths` from **main's** copy of the file (with `yq`), turns each into a `:(glob)` pathspec so `**` and `*` match the way GitHub's filters do, and prints `git diff --name-only` between the two SHAs.

- **No output:** `main` moved only in unrelated paths (or not at all), so the deploy proceeds with the tested SHA.
- **Output, and a newer run exists:** the job asks the Actions API for runs of the same workflow on `main` with a higher run number whose conclusion is not `cancelled`. If there is one, it emits a notice, sets `superseded=true`, and the deploy steps are skipped (the job succeeds). The newer run deploys the target.
- **Output, and no newer run:** the job fails with an error asking you to re-run all jobs. This keeps a push that triggers no run (for example `[skip ci]`) red instead of silently leaving the target stale.

### `agent` job (`deploy.yml`)

30-minute timeout. It checks out the tip SHA and runs the setup action with `web: false` (no pnpm install). Then it:

1. Writes `.env` with the runtime variables `LANGSMITH_GATEWAY`, `LANGSMITH_GATEWAY_API_KEY`, `TYPESAFE_BASE_URL`, `TYPESAFE_API_KEY`, `OAUTH_CLIENT_ID` and `ALLOWED_ORGANIZATION_ID`. Both API keys come from the `LC_GATEWAY_KEY` repository secret; the two sign-in values come from the repository variables `OAUTH_CLIENT_ID` and `LANGSMITH_ORGANIZATION_ID`. `langgraph deploy` re-sends this env file as the revision's secrets on every deploy, so the file must contain the *complete* runtime set. A variable left out could be dropped by a redeploy.
2. Runs the superseded check against `deploy.yml`.
3. Unless superseded, runs `mise run deploy -- --no-input` with the `LANGSMITH_API_KEY` repository secret. This builds and pushes the image only; the web UI ships through `pages.yml`.
4. Unless superseded, runs `mise run agent:tag` (`scripts/agent-tags.sh`) with the same key. The script looks up the `langchain-chess` agent through `langsmith api`, then tags the `langchain-chess-positions` dataset (if it exists; tagging it also tags its experiments) and each environment's tracing project with the agent's tag value. Tagging upserts, so every deploy re-tags and picks up resources added since.

At runtime `ServerSettings` (`apps/server/langchain_chess_server/settings.py`) reads the shell, then `.env`, and rejects `LANGSMITH_GATEWAY_API_KEY`, `TYPESAFE_API_KEY` or `TYPESAFE_BASE_URL` when set but blank. `make_graph` constructs it for each run (reads, updates and introspection without an execution runtime get a credential-free graph shape instead), so an empty secret written into the deployment `.env` makes runs fail loudly instead of falling back silently to another key.

The two sign-in variables are handled the other way: `ServerSettings` treats a blank `OAUTH_CLIENT_ID` or `ALLOWED_ORGANIZATION_ID` as unset. The workflow writes both even before the OAuth app exists, so an unset repository variable expands to an empty value. With either value unset, `auth.py` refuses every Bearer token, but API keys still work. The deployment therefore starts safely before sign-in is configured. `auth.py` caches its access policy for the life of the process, so changing these variables takes effect only after a redeploy.

### `pages` workflow (`pages.yml`)

The whole workflow is skipped until the repository variable `VITE_API_URL` (the agent deployment's API URL) is set: `tip` requires both `main` and a non-empty `VITE_API_URL`. Its concurrency group is `pages-${{ github.ref }}` with `queue: max`, like the others.

The `build` job (15-minute timeout) sets up without Python (`python: false`), runs the superseded check against `pages.yml`, and then, unless superseded, runs `pnpm --dir apps/web exec vp build` with `BASE_PATH=/<repository name>/` (the site lives under that path), `VITE_API_URL`, and the sign-in build variables `VITE_OAUTH_CLIENT_ID`, `VITE_LANGSMITH_ORGANIZATION_ID` and `VITE_LANGSMITH_SSO_SLUG`. These three take their values from the repository variables `OAUTH_CLIENT_ID`, `LANGSMITH_ORGANIZATION_ID` and `LANGSMITH_SSO_SLUG`. Without a client id the UI offers API keys only (`langsmithAppConfig` in `apps/web/src/auth/config.ts`), and a client id built without the organization id is reported as a configuration problem rather than silently offering sign-in. `apps/web/vite.config.ts` takes `base` from `BASE_PATH` (default `/`) and `build.outDir` from `OUT_DIR` (default `dist`, with `emptyOutDir: true`), and builds both `index.html` and the `render.html` LangSmith renderer. The job then uploads `apps/web/dist` with `actions/upload-pages-artifact`. A separate `deploy` job, skipped when `build` reported `superseded`, runs `actions/configure-pages` and `actions/deploy-pages` in the `github-pages` environment with `pages: write` and `id-token: write`.

The UI's `apiUrl()` returns `VITE_API_URL` when it is non-empty and otherwise `http://localhost:2024` (`langgraph dev`), so the Pages site talks to the deployed agent. Changing `VITE_API_URL` touches no watched path, so republish by dispatching `pages.yml` by hand. The OAuth variables are read by both `pages.yml` and `deploy.yml`, so after changing them dispatch both workflows.

### `review` job (`deploy-review.yml`)

15-minute timeout. The whole workflow is skipped until the repository variable `CUSTOM_APP_ID` is set: `tip` requires both `main` and a non-empty `CUSTOM_APP_ID`. The job sets up without Python (`python: false`) and runs the superseded check against `deploy-review.yml`. Then, unless superseded, in `apps/review` it writes `.langsmith/app.json` (`app_id` from `CUSTOM_APP_ID`, `name` `langchain-chess-review`) and runs `langsmith apps push` with `LANGSMITH_API_KEY`. The file is written here because the CLI reads the app id only from it, and it is gitignored (`/apps/review/.langsmith/`).

### `snapshot` job (`deploy-grader.yml`)

30-minute timeout. It sets up without web dependencies (`web: false`), runs the superseded check against `deploy-grader.yml`, and then, unless superseded, runs `uv run --all-packages python scripts/grader-snapshot.py` with the `LANGSMITH_API_KEY` secret and the optional `LANGSMITH_WORKSPACE_ID` repository variable. The same script backs `mise run review:snapshot` for manual builds.

The script stages a build context holding `docker/grader.Dockerfile`, wheels of `langchain-chess`, `langchain-chess-systemone` and `langchain-chess-cli` (`uv build --package … --wheel`), and a `requirements.txt` from `uv export --package langchain-chess-cli --frozen --no-dev --no-emit-workspace`. It then asks the LangSmith `SandboxClient` to build the snapshot `langchain-chess-grader` from that Dockerfile, tagging it `latest` so the review app's bare name resolves to it. The build runs in a LangSmith sandbox, so the runner needs no Docker. The Dockerfile starts from `ubuntu:24.04`, installs Stockfish 19 from a pinned URL checked against a SHA-256, copies `uv` 0.13, creates a Python 3.14 virtualenv at `/opt/lcchess` (with the interpreter kept in `/opt/python` so the venv survives into the snapshot), and installs the locked requirements and then the wheels (`--no-deps`) into it, with `STOCKFISH_PATH` set. This image does not use the uv workspace or `langgraph.json`, so `evals` plays no part in it.

## `ci.yml`

`ci.yml` runs on `pull_request` (except for changes only to `**/*.md`, `plans/**` or `openwiki/**`) and on `workflow_call` from the deploy workflows. The `workflow_call` input `ref` names the exact commit to check. Every job passes it to `actions/checkout`, and an empty value checks the triggering commit. The concurrency group is `ci-<PR number or run id>` with `cancel-in-progress: true`. A called run gets its own group, so a new merge never cancels the checks of a deploy in progress.

- **python** job: setup with `web: false`, then `mise run check:python` (ruff format check, ruff lint, `ty check`) and `mise run test:python` (`pytest -q -n auto` with the 100% coverage gate from the root pytest/coverage config; the `live` and `e2e` markers are deselected by default). The root config includes `evals/tests` and `--cov=langchain_chess_evals`, so evals is gated here even though it is never deployed. On failure it uploads `snapshot_report.html` as an artifact.
- **web** job: setup with `python: false`, then `mise run check:web` (`vp check`), `mise run test:web` (`vp run -r test` with 100% coverage thresholds), and `mise run review:size`. That last task builds `apps/review` and runs `scripts/upload-size.mjs`, because `langsmith apps push` uploads the directory whole with a budget of 5 MiB, 500 files, text only.
- **e2e** job: full setup, `uv run playwright install --with-deps chromium`, then `mise run test:e2e` (`pytest -m e2e --no-cov -q`). The e2e fixtures start `langgraph dev` with a fake-model graph, build the web UI with `vp build` into a temporary directory (`OUT_DIR`) against that server's URL (`VITE_API_URL`), serve the build from another origin as GitHub Pages does, and drive it in Chromium.

### Shared setup action

`.github/actions/setup/action.yml` is a composite action with `python` and `web` inputs (both default `true`). It runs these steps in order:

1. Enables Socket Firewall (`socketdev/action`, `firewall-free`).
2. Installs mise tools through `jdx/mise-action` (its cache is saved only on `main`).
3. When `python` is true, restores (or on `main`, saves) the uv cache, then runs `sfw uv sync --all-packages --all-groups --locked`, which fails on a stale `uv.lock`.
4. When `web` is true, restores (or on `main`, saves) the pnpm store, then runs `sfw pnpm install --frozen-lockfile`.

Package caches (the uv cache and uv-managed Python, keyed on `uv.lock` and `.python-version`; the pnpm store, keyed on `pnpm-lock.yaml`) are saved only on `main`. Other refs only restore (with prefix `restore-keys`), because caches scoped to one PR can't be read by other PRs. The `main` save steps deliberately have no `restore-keys`, so a store seeded from an older key does not keep growing.

## Secrets and variables

Only names are listed here; values live in the repository settings.

| Name | Kind | Used by |
|---|---|---|
| `LANGSMITH_API_KEY` | repository secret | `mise run deploy` and `mise run agent:tag` (agent), `langsmith apps push` (review), `grader-snapshot.py` (grader) |
| `LC_GATEWAY_KEY` | repository secret | written into the agent `.env` as `LANGSMITH_GATEWAY_API_KEY` and `TYPESAFE_API_KEY` |
| `VITE_API_URL` | repository variable | the agent deployment's API URL baked into the Pages build; the Pages workflow skips while it is empty |
| `OAUTH_CLIENT_ID` | repository variable | agent `.env` (`OAUTH_CLIENT_ID`) and Pages build (`VITE_OAUTH_CLIENT_ID`) |
| `LANGSMITH_ORGANIZATION_ID` | repository variable | agent `.env` (`ALLOWED_ORGANIZATION_ID`) and Pages build (`VITE_LANGSMITH_ORGANIZATION_ID`) |
| `LANGSMITH_SSO_SLUG` | repository variable | Pages build (`VITE_LANGSMITH_SSO_SLUG`), when the org signs in through SSO |
| `CUSTOM_APP_ID` | repository variable | review app id; the review workflow skips while it is empty |
| `LANGSMITH_WORKSPACE_ID` | repository variable | grader snapshot; needed when the API key reaches more than one workspace |

## Local smoke builds and manual deploys

- Build the image locally without deploying: `uv run --all-packages langgraph build -t langchain-chess:smoke`. Like the deployed image, it contains no UI.
- Build the web UI locally: `pnpm --dir apps/web exec vp build` writes `apps/web/dist`.
- Manual deploy from a workstation: `mise run deploy`. It needs Docker with buildx, `LANGSMITH_API_KEY` in the environment, and a complete `.env` with the runtime variables listed above. The task itself advises deploying from CI (a local `.env` describes the local environment and would be sent as the deployment's secrets), so prefer `workflow_dispatch` from `main`, which also gates the deploy on CI.
- Republish the UI: dispatch `pages.yml` from `main`.
- Re-tag the agent's resources by hand: `mise run agent:tag`.
- Rebuild the grader snapshot by hand: `mise run review:snapshot` (reads `.env`).
- Check the review app's upload budget: `mise run review:size`.

## Changing things safely

- **Adding a workspace member:** add it to the root `members` and `[tool.uv.sources]` (not to the member's own manifest), add an `ADD` line to `dockerfile_lines` (and confirm with a smoke build), add it to the pytest/ruff/ty/coverage lists in the root `pyproject.toml`, and decide which deploy workflows it affects. Add its paths to a workflow's `on.push.paths` only if that target ships it; like `evals`, a tooling-only member needs none.
- **Adding a runtime environment variable:** add it to the `.env` heredoc in the `agent` job. Otherwise the next deploy won't carry it.
- **Adding a server route:** keep it clear of the Agent Server's own paths (`/threads`, `/runs`, `/assistants`, `/store`, `/ui`, `/ok`), since custom routes shadow them.
- **New build input for the server, UI, review app or grader:** add its path to the matching workflow's `on.push.paths`. UI inputs belong in `pages.yml`, not `deploy.yml`. `superseded.sh` reads the same list, so it needs no separate change.
- **Adding another deploy target:** give it its own workflow and concurrency group. Queued-run replacement is safe only when every run of a workflow deploys the same target.
- **Excluding files from the image:** edit `.dockerignore`.
