"""Cycles 13/16: embed builders and aggregation — pure data in, embeds out."""

from reviews.embeds import review_embed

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
