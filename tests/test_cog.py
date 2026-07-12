"""Cycles 14-15: command wiring, with mocked ctx and scripted bot.wait_for."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from reviews import storage
from reviews.reviews import Reviews

LABELS = ("Name of show", "Season", "Quality", "Entertainment Gotten", "Would I watch it again")


@pytest.fixture
def config(config):
    storage.register_defaults(config)
    return config


@pytest.fixture
def cog(config):
    bot = MagicMock()
    bot.wait_for = AsyncMock()
    cog = Reviews.__new__(Reviews)  # skip __init__'s Config.get_conf
    cog.bot = bot
    cog.config = config
    cog.__init_subclass__ = None  # unused; keeps linters quiet
    return cog


@pytest.fixture
def ctx(cog, empty_guild):
    author = SimpleNamespace(id=42, display_name="daniel")
    channel = SimpleNamespace(id=7)
    return SimpleNamespace(
        guild=empty_guild,
        author=author,
        channel=channel,
        send=AsyncMock(),
        bot=cog.bot,
    )


async def add_tv_shows(cog, ctx):
    await cog.reviewset_addcategory.callback(cog, ctx, "TV Shows", *LABELS)


class TestReviewsetAddcategory:
    async def test_stores_category(self, cog, ctx, config, empty_guild):
        await add_tv_shows(cog, ctx)
        got = await storage.get_category(config, empty_guild, "tv shows")
        assert got["name"] == "TV Shows"
        assert got["item_label"] == "Name of show"
        assert got["again_label"] == "Would I watch it again"
        ctx.send.assert_awaited()

    async def test_duplicate_rejected(self, cog, ctx, config, empty_guild):
        await add_tv_shows(cog, ctx)
        await cog.reviewset_addcategory.callback(cog, ctx, "tv  SHOWS", *LABELS)
        cats = await storage.list_categories(config, empty_guild)
        assert len(cats) == 1
        assert "already exists" in ctx.send.await_args.args[0]


class TestReviewsetList:
    async def test_empty_says_so(self, cog, ctx):
        await cog.reviewset_list.callback(cog, ctx)
        assert "no review categories" in ctx.send.await_args.args[0].casefold()

    async def test_lists_categories(self, cog, ctx):
        await add_tv_shows(cog, ctx)
        await cog.reviewset_list.callback(cog, ctx)
        embed = ctx.send.await_args.kwargs["embed"]
        assert "TV Shows" in str(embed.to_dict())


class TestReviewsetRemovecategory:
    async def test_confirmed_removal_deletes_reviews_too(
        self, cog, ctx, config, empty_guild
    ):
        await add_tv_shows(cog, ctx)
        await storage.save_review(
            config,
            empty_guild,
            "tv shows",
            {"item": "X", "sub_item": "Y", "author_id": 42},
        )
        cog.bot.wait_for.return_value = SimpleNamespace(content="yes")
        await cog.reviewset_removecategory.callback(cog, ctx, name="TV Shows")
        assert await storage.get_category(config, empty_guild, "TV Shows") is None
        assert await storage.get_items_in_category(config, empty_guild, "tv shows") == {}

    async def test_unconfirmed_removal_keeps_category(
        self, cog, ctx, config, empty_guild
    ):
        await add_tv_shows(cog, ctx)
        cog.bot.wait_for.return_value = SimpleNamespace(content="no")
        await cog.reviewset_removecategory.callback(cog, ctx, name="TV Shows")
        assert await storage.get_category(config, empty_guild, "TV Shows") is not None

    async def test_missing_category_reports(self, cog, ctx):
        await cog.reviewset_removecategory.callback(cog, ctx, name="nope")
        assert "no category" in ctx.send.await_args.args[0].casefold()
