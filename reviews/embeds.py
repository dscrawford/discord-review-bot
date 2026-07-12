"""Embed builders — pure functions from category/review dicts to discord.Embed."""

import discord

_THUMB = {True: "👍", False: "👎"}
_CHECK = {True: "✅", False: "❌"}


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
