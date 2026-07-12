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


def category_listing_embed(categories: dict) -> discord.Embed:
    """One field per category, showing its labels."""
    embed = discord.Embed(title="Review categories", color=discord.Color.blurple())
    for category in categories.values():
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
