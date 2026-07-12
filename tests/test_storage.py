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


def make_review(user_id=1, item="Severance", sub_item="Season 1", quality=9):
    return {
        "item": item,
        "sub_item": sub_item,
        "quality": quality,
        "scale": 5,
        "liked": True,
        "recommend": True,
        "again": True,
        "comment": "Great.",
        "author_id": user_id,
        "author_name": f"user{user_id}",
        "timestamp": "2026-07-12T00:00:00+00:00",
    }


class TestReviews:
    async def test_save_and_fetch(self, config, empty_guild):
        review = make_review()
        replaced = await storage.save_review(config, empty_guild, "tv shows", review)
        assert replaced is False
        got = await storage.get_reviews_for_item(
            config, empty_guild, "tv shows", "severance", "SEASON 1"
        )
        assert got == [review]

    async def test_same_user_same_item_replaces(self, config, empty_guild):
        await storage.save_review(config, empty_guild, "tv shows", make_review(quality=9))
        replaced = await storage.save_review(
            config, empty_guild, "tv shows", make_review(quality=3)
        )
        assert replaced is True
        got = await storage.get_reviews_for_item(
            config, empty_guild, "tv shows", "Severance", "Season 1"
        )
        assert len(got) == 1
        assert got[0]["quality"] == 3

    async def test_different_sub_item_coexists(self, config, empty_guild):
        await storage.save_review(config, empty_guild, "tv shows", make_review())
        replaced = await storage.save_review(
            config, empty_guild, "tv shows", make_review(sub_item="Season 2")
        )
        assert replaced is False
        items = await storage.get_items_in_category(config, empty_guild, "tv shows")
        assert len(items) == 2

    async def test_different_user_coexists(self, config, empty_guild):
        await storage.save_review(config, empty_guild, "tv shows", make_review(user_id=1))
        replaced = await storage.save_review(
            config, empty_guild, "tv shows", make_review(user_id=2)
        )
        assert replaced is False
        got = await storage.get_reviews_for_item(
            config, empty_guild, "tv shows", "Severance", "Season 1"
        )
        assert {r["author_id"] for r in got} == {1, 2}

    async def test_empty_category_has_no_items(self, config, empty_guild):
        assert await storage.get_items_in_category(config, empty_guild, "tv shows") == {}
        assert (
            await storage.get_reviews_for_item(config, empty_guild, "tv shows", "x", "y")
            == []
        )
