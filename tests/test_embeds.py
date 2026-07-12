"""Cycles 13/16: embed builders and aggregation — pure data in, embeds out."""

from reviews.embeds import (
    aggregate,
    item_listing_embed,
    item_summary_embed,
    review_embed,
)

CATEGORY = {
    "name": "TV Shows",
    "item_label": "Name of show",
    "sub_item_label": "Season",
    "quality_label": "Quality",
    "scale_label": "Entertainment Gotten",
    "again_label": "Would I watch it again",
}

REVIEW = {
    "item": "Severance",
    "sub_item": "Season 1",
    "quality": 9,
    "scale": 5,
    "liked": True,
    "recommend": True,
    "again": False,
    "comment": "Great.",
    "author_id": 1,
    "author_name": "daniel",
    "timestamp": "2026-07-12T00:00:00+00:00",
}


def field_map(embed):
    data = embed.to_dict()
    return {f["name"]: f["value"] for f in data.get("fields", [])}


class TestReviewEmbed:
    def test_title_and_comment(self):
        embed = review_embed(CATEGORY, REVIEW, replaced=False)
        data = embed.to_dict()
        assert data["title"] == "Severance — Season 1"
        assert data["description"] == "Great."

    def test_labeled_fields_with_glyphs(self):
        fields = field_map(review_embed(CATEGORY, REVIEW, replaced=False))
        assert fields["Quality"] == "9/10"
        assert fields["Entertainment Gotten"] == "5/5"
        assert fields["Do I like it"] == "👍"
        assert fields["Would I recommend it"] == "✅"
        assert fields["Would I watch it again"] == "❌"

    def test_footer_credits_author(self):
        embed = review_embed(CATEGORY, REVIEW, replaced=False)
        footer = embed.to_dict()["footer"]["text"]
        assert "daniel" in footer
        assert "replace" not in footer.casefold()

    def test_replaced_noted_in_footer(self):
        embed = review_embed(CATEGORY, REVIEW, replaced=True)
        assert "replace" in embed.to_dict()["footer"]["text"].casefold()

    def test_empty_comment_omits_description(self):
        review = dict(REVIEW, comment="")
        data = review_embed(CATEGORY, review, replaced=False).to_dict()
        assert "description" not in data or not data["description"]


class TestAggregate:
    def test_averages_and_percentages(self):
        reviews = [
            dict(REVIEW, quality=10, scale=5, liked=True, recommend=True, again=True),
            dict(REVIEW, quality=5, scale=2, liked=False, recommend=True, again=False),
        ]
        agg = aggregate(reviews)
        assert agg["count"] == 2
        assert agg["avg_quality"] == 7.5
        assert agg["avg_scale"] == 3.5
        assert agg["pct_liked"] == 50
        assert agg["pct_recommend"] == 100
        assert agg["pct_again"] == 50

    def test_rounding(self):
        reviews = [dict(REVIEW, quality=q) for q in (9, 9, 8)]
        assert aggregate(reviews)["avg_quality"] == 8.7

    def test_empty(self):
        assert aggregate([]) == {"count": 0}


class TestItemListingEmbed:
    def test_lists_items_with_counts_and_averages(self):
        items = {
            "severance\x1fseason 1": {
                "1": dict(REVIEW, quality=9),
                "2": dict(REVIEW, quality=7, author_id=2, author_name="alex"),
            },
            "severance\x1fseason 2": {"1": dict(REVIEW, sub_item="Season 2")},
        }
        text = str(item_listing_embed(CATEGORY, items).to_dict())
        assert "Severance" in text
        assert "Season 1" in text and "Season 2" in text
        assert "2 reviews" in text and "1 review" in text
        assert "8.0" in text  # avg of 9 and 7


class TestItemSummaryEmbed:
    def test_field_per_sub_item_with_stats_and_authors(self):
        groups = {
            "Season 1": [
                dict(REVIEW, quality=9),
                dict(REVIEW, quality=7, liked=False, author_name="alex"),
            ]
        }
        data = item_summary_embed(CATEGORY, "Severance", groups).to_dict()
        assert data["title"] == "Severance"
        (field,) = data["fields"]
        assert field["name"] == "Season 1"
        assert "8.0/10" in field["value"]
        assert "50%" in field["value"]
        assert "daniel" in field["value"] and "alex" in field["value"]
