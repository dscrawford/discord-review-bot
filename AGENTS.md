# discord-review-bot

A Red-DiscordBot (Red 3.5.x) cog repo. One cog: `reviews` — admin-defined review
categories + a guided in-channel review wizard. Python 3.11 (Red requires <3.12),
discord.py 2.x under Red, pytest with Red's own fixtures.

## Setup

```sh
nix develop        # or `direnv allow` — creates .venv, pip-installs Red-DiscordBot + pytest
```

All commands below assume the dev shell (or activated `.venv`).

## Test

```sh
pytest                                                    # full suite
pytest tests/test_wizard.py::TestBuildQuestions -x        # single class/test
```

Strict TDD: write the failing test FIRST, watch it fail, implement, watch it pass,
commit. One red→green cycle per commit.

## Run (manual integration)

No automated way to run against Discord. Use a local Red instance:
`redbot-setup` once (needs a bot token with the *message content intent*), then
`redbot <instance> --dev`; in Discord `[p]addpath <this repo>` + `[p]load reviews`,
and `[p]reload reviews` after edits.

## Lint & Typecheck

_None configured yet._ Pyright runs in-editor via `[tool.pyright]` in pyproject.toml
(points at `.venv`).

## Code Style & Conventions

- Logic modules are pure and Discord-free where possible: `parsing.py` and the wizard
  engine take/return plain data; the wizard gets I/O injected (`ask`, `wait_for_reply`)
  so tests never need Discord objects.
- `storage.py` functions take `(config, guild, ...)` explicitly — no hidden state.
- Embed builders (`embeds.py`) are pure: dicts in, `discord.Embed` out; tests assert
  on `embed.to_dict()`.
- Parsers raise `ParseError` with a user-facing message in `.args[0]`.
- Immutable style: build new dicts, don't mutate inputs. Small focused files
  (~200–400 lines).
- User-facing errors are friendly one-liners; validation happens at every boundary.

## Architecture

```
reviews/            the cog package (what Red's Downloader installs)
  __init__.py       async setup() → adds Reviews cog
  reviews.py        Cog + commands: [p]reviewset (admin), [p]review, [p]reviews
  wizard.py         Question spec + run_wizard engine (injected I/O, no Discord)
  parsing.py        pure answer validators
  embeds.py         pure embed builders + aggregate()
  storage.py        Config schema (identifier 2026071201) + guild-scoped helpers
tests/              pytest; conftest imports redbot.pytest.core fixtures
info.json           repo-level Downloader manifest (cog-level one in reviews/)
```

Data model: per-guild Config — `categories` (slug → labels dict) and `reviews`
(category slug → item_key → user id → review dict). `item_key` =
`slugify(item) + "\x1f" + slugify(sub_item)`; same user + same key ⇒ replace.

## Boundaries / Do Not Touch

- `.venv/`, `.direnv/`, `__pycache__/` — generated, gitignored.
- `flake.lock` — only via `nix flake update`.
- Never commit tokens; the bot token lives in Red's instance config, not this repo.
- Don't change `CONFIG_IDENTIFIER` in `storage.py` — it would orphan stored data.

## Commits & PRs

Conventional commits (`feat:`, `fix:`, `chore:`, `docs:`, `test:`, ...). Tests must
pass before commit. Commit early and often — one TDD cycle per commit.

## Gotchas

- Red is NOT in nixpkgs; the flake pip-installs it into `.venv` (manylinux wheels
  need `LD_LIBRARY_PATH` with libstdc++/zlib — already set in flake.nix).
- Python must stay <3.12 until Red supports it.
- Red's pytest fixtures (`config`, `empty_guild`, ...) come from
  `redbot.pytest.core` via `tests/conftest.py`; our conftest-level `config` fixture
  shadows Red's to register this cog's defaults.
- A wizard reply that starts with the bot prefix is consumed as an answer AND runs as
  a command (documented wart, not engineered around).
- Slash commands are not used; everything is classic prefix commands.
