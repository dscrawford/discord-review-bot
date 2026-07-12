# discord-review-bot

A [Red-DiscordBot](https://docs.discord.red/en/stable/) cog repo containing **Reviews** —
structured reviews for anything, with admin-defined categories.

Server admins define what gets reviewed (TV shows, restaurants, games, ...) with custom
labels. Members then answer a fixed sequence of questions in-channel:

1. Item name (e.g. *Name of show*)
2. Sub-item (e.g. *Season*)
3. Quality: 0–10
4. A 0–5 scale (e.g. *Entertainment Gotten*, *Satisfaction*)
5. Do I like it? 👍/👎 (neutral counts as 👎)
6. Would I recommend it? ✅/❌
7. Would I \<do it\> again? ✅/❌ (label per category)
8. Comment (or `skip`)

The finished review is posted as an embed. Re-reviewing the same item + sub-item
replaces your previous review.

## Install (on a running Red instance)

```
[p]repo add reviewbot <this repo's git URL>
[p]cog install reviewbot reviews
[p]load reviews
```

## Usage

```
[p]reviewset addcategory "TV Shows" "Name of show" "Season" "Quality" "Entertainment Gotten" "Would I watch it again"
[p]reviewset list
[p]reviewset removecategory TV Shows

[p]review TV Shows                  # guided wizard; type `cancel` to stop
[p]reviews "TV Shows"               # all reviewed items with averages
[p]reviews "TV Shows" Severance     # one item, grouped by sub-item
```

`reviewset` requires admin or Manage Server permission. One review wizard per user per
server at a time (plus a 30 s per-user cooldown); each question times out after 120 s.

**Known wart:** a wizard reply that is itself a bot command (e.g. an answer starting
with your prefix) is consumed as the answer *and* triggers that command.

## Development

Requires Nix with flakes (or [direnv](https://direnv.net/): `direnv allow`).

```sh
nix develop            # creates .venv with Red-DiscordBot + pytest on first run
pytest                 # full test suite
pytest tests/test_wizard.py::test_cancel_beats_parsing -x   # single test

# manual testing against Discord (token with *message content intent* required)
redbot-setup           # once: create an instance named e.g. "dev"
redbot dev --dev
# then in Discord: [p]addpath /path/to/this/repo && [p]load reviews
# after edits: [p]reload reviews
```
