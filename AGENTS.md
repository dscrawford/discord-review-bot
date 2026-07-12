# discord-review-bot

> **⚠️ PROVISIONAL — unverified stub.** This repo is currently empty (no code, no
> commits). Every section below is intended scope, not detected fact. Do **not**
> trust any command here until it has been implemented and verified. Re-run
> `/agentize` once real code exists to regenerate this file from the actual repo.

A Discord bot for code review (intended purpose, inferred from the repo name — confirm
and rewrite this line once the project takes shape).

## Stack

_Not yet chosen._ Decide before writing code and record it here:
- Language / runtime: **TODO**
- Discord library: **TODO** (e.g. discord.js, discord.py, serenity)
- Package manager: **TODO**

## Setup

_No setup exists yet._ Add the real bootstrap command once dependencies are defined
(e.g. `npm install`, `uv sync`, or `direnv allow` if a `flake.nix` is added).

## Build / Run

_No build or run command yet._ Document the exact command to start the bot locally,
including how the bot token is supplied (see Gotchas).

## Test

_No test suite yet._ When adding one, document **both**:
- Full suite: **TODO**
- A single test/file: **TODO** (agents need this to iterate cheaply)

## Lint & Typecheck

_No linter/formatter/typechecker configured yet._ Once added, list the exact commands
and state that they must pass before a change is considered done.

## Code Style & Conventions

Applies once code exists (from the maintainer's global standards — keep only what
proves true for this repo):
- Prefer immutable data — return new objects, do not mutate in place.
- Many small, focused files (~200–400 lines; 800 max). Organize by feature, not type.
- Handle errors explicitly at every boundary; never silently swallow. Give
  user-facing Discord replies friendly messages; log full context server-side.
- Validate all external input (Discord payloads, API responses) at the boundary.

## Architecture

_Nothing built yet._ Sketch the key directories and their boundaries here as they
emerge (e.g. command handlers, Discord client wiring, review/analysis logic, config).

## Boundaries / Do Not Touch

Fill in as the project grows. At minimum, once present:
- Generated/vendored dirs (`node_modules/`, `dist/`, `build/`, `__pycache__/`, etc.)
- Lockfiles — let the package manager own them.
- **Secrets** — the Discord bot token and any API keys live in environment variables
  or a `.env` file that is **never committed**. Add `.env` to `.gitignore` early.

## Commits & PRs

- Conventional Commits format: `feat:`, `fix:`, `refactor:`, `docs:`, `test:`, `chore:`.
- Changes should pass lint, typecheck, and tests before commit (once those exist).

## Gotchas

- The bot needs a **Discord bot token** (and likely a registered application with the
  right gateway intents / OAuth scopes) to run at all. Document exactly which env vars
  and intents are required once known — this is the most common first-run blocker.
