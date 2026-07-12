"""Cycle 2: the package exposes an async setup() that adds a Reviews cog."""

from unittest.mock import AsyncMock

from reviews import setup as package_setup
from reviews.reviews import Reviews


async def test_setup_adds_reviews_cog():
    bot = AsyncMock()
    await package_setup(bot)
    bot.add_cog.assert_awaited_once()
    (cog,) = bot.add_cog.await_args.args
    assert isinstance(cog, Reviews)


async def test_cog_registers_guild_defaults():
    cog = Reviews(AsyncMock())
    defaults = cog.config.defaults["GUILD"]
    assert defaults["categories"] == {}
    assert defaults["reviews"] == {}
    assert cog._active == set()  # session-lock registry starts empty
