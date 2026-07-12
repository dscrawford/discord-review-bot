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
    cog._active = set()
    return cog


def scripted_messages(*contents):
    return [SimpleNamespace(content=c) for c in contents]

GOOD_ANSWERS = ("Severance", "Season 1", "9", "5", "👍", "✅", "❌", "Great.")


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

    @pytest.mark.parametrize("bad", ["", "   ", "x" * 81])
    async def test_invalid_labels_rejected(self, cog, ctx, config, empty_guild, bad):
        await cog.reviewset_addcategory.callback(cog, ctx, bad, *LABELS)
        await cog.reviewset_addcategory.callback(cog, ctx, "Food", bad, *LABELS[1:])
        assert await storage.list_categories(config, empty_guild) == {}
        assert "80" in ctx.send.await_args.args[0] or "empty" in ctx.send.await_args.args[0]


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


class TestReviewCommand:
    async def test_full_run_saves_and_posts_embed(self, cog, ctx, config, empty_guild):
        await add_tv_shows(cog, ctx)
        cog.bot.wait_for.side_effect = scripted_messages(*GOOD_ANSWERS)
        await cog.review.callback(cog, ctx, category_name="TV Shows")

        saved = await storage.get_reviews_for_item(
            config, empty_guild, "tv shows", "Severance", "Season 1"
        )
        assert len(saved) == 1
        assert saved[0]["quality"] == 9
        assert saved[0]["liked"] is True
        assert saved[0]["again"] is False
        assert saved[0]["author_id"] == 42
        assert saved[0]["timestamp"]

        embed = ctx.send.await_args.kwargs["embed"]
        assert "Severance" in str(embed.to_dict())
        assert cog._active == set()

    async def test_replacement_noted(self, cog, ctx, config, empty_guild):
        await add_tv_shows(cog, ctx)
        cog.bot.wait_for.side_effect = scripted_messages(*GOOD_ANSWERS)
        await cog.review.callback(cog, ctx, category_name="TV Shows")
        cog.bot.wait_for.side_effect = scripted_messages(*GOOD_ANSWERS)
        await cog.review.callback(cog, ctx, category_name="TV Shows")
        embed = ctx.send.await_args.kwargs["embed"]
        assert "replace" in embed.to_dict()["footer"]["text"].casefold()

    async def test_unknown_category_reports(self, cog, ctx):
        await cog.review.callback(cog, ctx, category_name="nope")
        assert "no category" in ctx.send.await_args.args[0].casefold()
        cog.bot.wait_for.assert_not_awaited()

    async def test_unknown_category_reply_cannot_ping(self, cog, ctx):
        # echoing user input back must never trigger mentions
        await cog.review.callback(cog, ctx, category_name="<@123456789012345678>")
        mentions = ctx.send.await_args.kwargs["allowed_mentions"]
        assert mentions.everyone is False
        assert mentions.users == [] or mentions.users is False
        assert mentions.roles == [] or mentions.roles is False

    async def test_double_session_rejected(self, cog, ctx, empty_guild):
        await add_tv_shows(cog, ctx)
        cog._active.add((empty_guild.id, 42))
        await cog.review.callback(cog, ctx, category_name="TV Shows")
        assert "in progress" in ctx.send.await_args.args[0].casefold()
        cog.bot.wait_for.assert_not_awaited()

    async def test_cancel_sends_notice_and_releases_lock(
        self, cog, ctx, config, empty_guild
    ):
        await add_tv_shows(cog, ctx)
        cog.bot.wait_for.side_effect = scripted_messages("cancel")
        await cog.review.callback(cog, ctx, category_name="TV Shows")
        assert "cancel" in ctx.send.await_args.args[0].casefold()
        assert cog._active == set()
        assert await storage.get_items_in_category(config, empty_guild, "tv shows") == {}

    async def test_timeout_sends_notice_and_releases_lock(self, cog, ctx):
        import asyncio

        await add_tv_shows(cog, ctx)
        cog.bot.wait_for.side_effect = asyncio.TimeoutError
        await cog.review.callback(cog, ctx, category_name="TV Shows")
        assert "timed out" in ctx.send.await_args.args[0].casefold()
        assert cog._active == set()

    async def test_retry_exhaustion_sends_notice(self, cog, ctx):
        await add_tv_shows(cog, ctx)
        cog.bot.wait_for.side_effect = scripted_messages(" ", " ", " ", " ")
        await cog.review.callback(cog, ctx, category_name="TV Shows")
        assert "invalid" in ctx.send.await_args.args[0].casefold()
        assert cog._active == set()


async def submit_review(cog, ctx, *answers):
    cog.bot.wait_for.side_effect = scripted_messages(*answers)
    await cog.review.callback(cog, ctx, category_name="TV Shows")


class TestReviewsSummaryCommand:
    async def test_unknown_category_reports(self, cog, ctx):
        await cog.reviews.callback(cog, ctx, category_name="nope")
        assert "no category" in ctx.send.await_args.args[0].casefold()

    async def test_empty_category_reports(self, cog, ctx):
        await add_tv_shows(cog, ctx)
        await cog.reviews.callback(cog, ctx, category_name="TV Shows")
        assert "no reviews yet" in ctx.send.await_args.args[0].casefold()

    async def test_lists_items(self, cog, ctx):
        await add_tv_shows(cog, ctx)
        await submit_review(cog, ctx, *GOOD_ANSWERS)
        await cog.reviews.callback(cog, ctx, category_name="TV Shows")
        embed = ctx.send.await_args.kwargs["embed"]
        assert "Severance" in str(embed.to_dict())

    async def test_item_summary_groups_sub_items(self, cog, ctx):
        await add_tv_shows(cog, ctx)
        await submit_review(cog, ctx, *GOOD_ANSWERS)
        await submit_review(
            cog, ctx, "Severance", "Season 2", "7", "3", "👎", "❌", "❌", "skip"
        )
        await cog.reviews.callback(cog, ctx, category_name="TV Shows", item="severance")
        data = ctx.send.await_args.kwargs["embed"].to_dict()
        assert data["title"] == "Severance"
        assert {f["name"] for f in data["fields"]} == {"Season 1", "Season 2"}

    async def test_item_without_reviews_reports(self, cog, ctx):
        await add_tv_shows(cog, ctx)
        await cog.reviews.callback(cog, ctx, category_name="TV Shows", item="ghost")
        assert "no reviews" in ctx.send.await_args.args[0].casefold()
        assert "allowed_mentions" in ctx.send.await_args.kwargs


class TestCommandGuards:
    def test_reviewset_requires_privileges(self, cog):
        assert cog.reviewset.checks  # guild_only + admin_or_permissions

    def test_user_commands_are_guild_only(self, cog):
        assert cog.review.checks
        assert cog.reviews.checks

    def test_review_has_cooldown(self, cog):
        assert cog.review._buckets._cooldown is not None
