"""Config schema and access helpers for the Reviews cog."""

import discord
from redbot.core import Config

CONFIG_IDENTIFIER = 2026071201

# Unit separator: cannot collide with anything a user can type in one answer.
_ITEM_KEY_SEP = "\x1f"


class CategoryExists(Exception):
    """A category with the same slug already exists in this guild."""


def slugify(name: str) -> str:
    """Casefold and collapse whitespace — the canonical key form."""
    return " ".join(name.casefold().split())


def make_item_key(item: str, sub_item: str) -> str:
    return slugify(item) + _ITEM_KEY_SEP + slugify(sub_item)


async def add_category(config: Config, guild: discord.Guild, category: dict) -> None:
    slug = slugify(category["name"])
    async with config.guild(guild).categories() as categories:
        if slug in categories:
            raise CategoryExists(category["name"])
        categories[slug] = category


async def get_category(config: Config, guild: discord.Guild, name: str) -> dict | None:
    categories = await config.guild(guild).categories()
    return categories.get(slugify(name))


async def list_categories(config: Config, guild: discord.Guild) -> dict:
    return await config.guild(guild).categories()


async def remove_category(config: Config, guild: discord.Guild, name: str) -> bool:
    """Remove a category and all of its reviews. Returns False if absent."""
    slug = slugify(name)
    categories = await config.guild(guild).categories()
    if slug not in categories:
        return False
    # Two separate Config transactions: drop reviews first so a crash between
    # them leaves an empty category rather than orphaned, invisible reviews.
    async with config.guild(guild).reviews() as reviews:
        reviews.pop(slug, None)
    async with config.guild(guild).categories() as categories:
        del categories[slug]
    return True


def get_config(cog) -> Config:
    """Create the cog's Config with guild defaults registered."""
    config = Config.get_conf(cog, identifier=CONFIG_IDENTIFIER, force_registration=True)
    register_defaults(config)
    return config


async def save_review(
    config: Config, guild: discord.Guild, category_slug: str, review: dict
) -> bool:
    """Store a review; returns True if it replaced the user's previous one."""
    item_key = make_item_key(review["item"], review["sub_item"])
    user_key = str(review["author_id"])
    async with config.guild(guild).reviews() as reviews:
        item_reviews = reviews.setdefault(category_slug, {}).setdefault(item_key, {})
        replaced = user_key in item_reviews
        item_reviews[user_key] = review
    return replaced


async def get_reviews_for_item(
    config: Config, guild: discord.Guild, category_slug: str, item: str, sub_item: str
) -> list[dict]:
    items = await get_items_in_category(config, guild, category_slug)
    return list(items.get(make_item_key(item, sub_item), {}).values())


async def get_items_in_category(
    config: Config, guild: discord.Guild, category_slug: str
) -> dict:
    """item_key -> {user_id: review} for one category."""
    reviews = await config.guild(guild).reviews()
    return reviews.get(category_slug, {})


def register_defaults(config: Config) -> None:
    config.register_guild(
        # slug -> {name, item_label, sub_item_label, quality_label, scale_label, again_label}
        categories={},
        # category slug -> item_key -> str(user_id) -> review dict
        reviews={},
    )
