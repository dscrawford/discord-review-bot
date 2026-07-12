"""Embed builders — pure functions from category/review dicts to discord.Embed."""

import discord

_THUMB = {True: "👍", False: "👎"}
_CHECK = {True: "✅", False: "❌"}


def aggregate(reviews: list[dict]) -> dict:
    """Averages and percentages over a list of reviews; {'count': 0} when empty."""
    if not reviews:
        return {"count": 0}
    count = len(reviews)
    return {
        "count": count,
        "avg_quality": round(sum(r["quality"] for r in reviews) / count, 1),
        "avg_scale": round(sum(r["scale"] for r in reviews) / count, 1),
        "pct_liked": round(100 * sum(r["liked"] for r in reviews) / count),
        "pct_recommend": round(100 * sum(r["recommend"] for r in reviews) / count),
        "pct_again": round(100 * sum(r["again"] for r in reviews) / count),
    }


_MAX_AUTHOR_LINES = 10
_MAX_COMMENT_LEN = 60

# Discord hard limits, with headroom: field value 1024, description 4096, 25 fields.
_FIELD_VALUE_BUDGET = 1000
_DESCRIPTION_BUDGET = 4000
_MAX_FIELDS = 25


def _join_within(lines: list[str], budget: int, more_word: str) -> str:
    """Join lines, dropping the tail with an '…and N more' note if over budget."""
    kept: list[str] = []
    used = 0
    for index, line in enumerate(lines):
        if used + len(line) + 1 > budget:
            kept.append(f"…and {len(lines) - index} more {more_word}")
            break
        kept.append(line)
        used += len(line) + 1
    return "\n".join(kept)


def _plural_reviews(count: int) -> str:
    return f"{count} review" if count == 1 else f"{count} reviews"


def item_listing_embed(category: dict, items: dict) -> discord.Embed:
    """One line per reviewed (item, sub-item) with count and average quality."""
    lines = []
    for per_user in items.values():
        reviews = list(per_user.values())
        agg = aggregate(reviews)
        first = reviews[0]
        lines.append(
            f"**{first['item']}** — {first['sub_item']} · "
            f"{_plural_reviews(agg['count'])} · "
            f"avg {category['quality_label']} {agg['avg_quality']}/10"
        )
    return discord.Embed(
        title=f"{category['name']} reviews",
        description=_join_within(lines, _DESCRIPTION_BUDGET, "items"),
        color=discord.Color.blurple(),
    )


def item_summary_embed(
    category: dict, item_display: str, groups: dict[str, list[dict]]
) -> discord.Embed:
    """One field per sub-item, with aggregate stats and per-author lines."""
    embed = discord.Embed(title=item_display, color=discord.Color.blurple())
    for position, (sub_item, reviews) in enumerate(groups.items()):
        if position == _MAX_FIELDS - 1 and len(groups) > _MAX_FIELDS:
            embed.add_field(
                name="…", value=f"and {len(groups) - position} more", inline=False
            )
            break
        agg = aggregate(reviews)
        lines = [
            f"Avg {category['quality_label']}: {agg['avg_quality']}/10 · "
            f"Avg {category['scale_label']}: {agg['avg_scale']}/5",
            f"👍 {agg['pct_liked']}% · Recommend {agg['pct_recommend']}% · "
            f"Again {agg['pct_again']}% · {_plural_reviews(agg['count'])}",
        ]
        for review in reviews[:_MAX_AUTHOR_LINES]:
            line = f"— {review['author_name']}: {review['quality']}/10"
            if review["comment"]:
                comment = review["comment"][:_MAX_COMMENT_LEN]
                line += f' "{comment}"'
            lines.append(line)
        embed.add_field(
            name=sub_item,
            value=_join_within(lines, _FIELD_VALUE_BUDGET, "reviews"),
            inline=False,
        )
    return embed


def category_listing_embed(categories: dict) -> discord.Embed:
    """One field per category, showing its labels."""
    embed = discord.Embed(title="Review categories", color=discord.Color.blurple())
    for position, category in enumerate(categories.values()):
        if position == _MAX_FIELDS - 1 and len(categories) > _MAX_FIELDS:
            embed.add_field(
                name="…", value=f"and {len(categories) - position} more", inline=False
            )
            break
        embed.add_field(
            name=category["name"],
            value=(
                f"{category['item_label']} / {category['sub_item_label']} · "
                f"{category['quality_label']} (0-10) · "
                f"{category['scale_label']} (0-5) · "
                f"{category['again_label']}?"
            ),
            inline=False,
        )
    return embed


def review_embed(category: dict, review: dict, *, replaced: bool) -> discord.Embed:
    embed = discord.Embed(
        title=f"{review['item']} — {review['sub_item']}",
        description=review["comment"] or None,
        color=discord.Color.blurple(),
    )
    embed.add_field(name=category["quality_label"], value=f"{review['quality']}/10")
    embed.add_field(name=category["scale_label"], value=f"{review['scale']}/5")
    embed.add_field(name="Do I like it", value=_THUMB[review["liked"]])
    embed.add_field(name="Would I recommend it", value=_CHECK[review["recommend"]])
    embed.add_field(name=category["again_label"], value=_CHECK[review["again"]])
    footer = f"Review by {review['author_name']}"
    if replaced:
        footer += " · replaces their previous review"
    embed.set_footer(text=footer)
    return embed
