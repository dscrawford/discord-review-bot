"""Cycles 11-12: Config-backed storage helpers, using Red's pytest fixtures."""

import pytest

from reviews import storage

CATEGORY = {
    "name": "TV Shows",
    "item_label": "Name of show",
    "sub_item_label": "Season",
    "quality_label": "Quality",
    "scale_label": "Entertainment Gotten",
    "again_label": "Would I watch it again",
}


@pytest.fixture
def config(config):
    """Red's config fixture with our guild defaults registered."""
    storage.register_defaults(config)
    return config


class TestSlugify:
    def test_casefolds_and_collapses_whitespace(self):
        assert storage.slugify("  TV   Shows ") == "tv shows"

    def test_distinct_names_stay_distinct(self):
        assert storage.slugify("food") != storage.slugify("fools")


class TestMakeItemKey:
    def test_normalizes_both_parts(self):
        assert storage.make_item_key(" Severance", "SEASON  2") == storage.make_item_key(
            "severance", "Season 2"
        )

    def test_separator_avoids_collisions(self):
        assert storage.make_item_key("a b", "c") != storage.make_item_key("a", "b c")


class TestCategories:
    async def test_add_and_get(self, config, empty_guild):
        await storage.add_category(config, empty_guild, CATEGORY)
        got = await storage.get_category(config, empty_guild, "tv SHOWS")
        assert got == CATEGORY

    async def test_get_missing_returns_none(self, config, empty_guild):
        assert await storage.get_category(config, empty_guild, "nope") is None

    async def test_add_collision_raises(self, config, empty_guild):
        await storage.add_category(config, empty_guild, CATEGORY)
        clone = dict(CATEGORY, name="tv  shows")
        with pytest.raises(storage.CategoryExists):
            await storage.add_category(config, empty_guild, clone)

    async def test_list(self, config, empty_guild):
        await storage.add_category(config, empty_guild, CATEGORY)
        cats = await storage.list_categories(config, empty_guild)
        assert list(cats) == ["tv shows"]
        assert cats["tv shows"]["name"] == "TV Shows"

    async def test_remove(self, config, empty_guild):
        await storage.add_category(config, empty_guild, CATEGORY)
        assert await storage.remove_category(config, empty_guild, "TV Shows") is True
        assert await storage.get_category(config, empty_guild, "TV Shows") is None
        assert await storage.remove_category(config, empty_guild, "TV Shows") is False
