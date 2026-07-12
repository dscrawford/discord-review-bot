"""The Reviews cog: admin-defined review categories + guided review wizard."""

import asyncio
from datetime import datetime, timezone

import discord
from redbot.core import commands

from . import embeds, storage, wizard

CONFIRM_TIMEOUT = 30
REPLY_TIMEOUT = 120
LABEL_MAX_LEN = 80

# For replies that echo user input back — never let them ping anyone.
_NO_MENTIONS = discord.AllowedMentions.none()


class Reviews(commands.Cog):
    """Review anything with admin-defined categories."""

    def __init__(self, bot):
        self.bot = bot
        self.config = storage.get_config(self)
        # (guild_id, user_id) pairs with a wizard in progress
        self._active: set[tuple[int, int]] = set()

    # -- user commands ------------------------------------------------------

    @commands.guild_only()
    @commands.cooldown(1, 30, commands.BucketType.user)
    @commands.command()
    async def review(self, ctx, *, category_name: str):
        """Write a review — I'll ask you each question in turn."""
        category = await storage.get_category(self.config, ctx.guild, category_name)
        if category is None:
            categories = await storage.list_categories(self.config, ctx.guild)
            available = ", ".join(c["name"] for c in categories.values()) or "none yet"
            await ctx.send(
                f"No category named `{category_name}` exists. Available: {available}.",
                allowed_mentions=_NO_MENTIONS,
            )
            return

        session = (ctx.guild.id, ctx.author.id)
        if session in self._active:
            await ctx.send(
                "You already have a review in progress here — "
                "finish it or type `cancel`."
            )
            return

        self._active.add(session)
        try:
            answers = await wizard.run_wizard(
                wizard.build_questions(category),
                ask=ctx.send,
                wait_for_reply=self._make_reply_waiter(ctx),
            )
        except wizard.WizardCancelled:
            await ctx.send("Review cancelled.")
        except wizard.WizardAborted:
            await ctx.send("Too many invalid answers — review abandoned.")
        except asyncio.TimeoutError:
            await ctx.send("Review timed out.")
        else:
            review = {
                **answers,
                "author_id": ctx.author.id,
                "author_name": ctx.author.display_name,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            slug = storage.slugify(category["name"])
            replaced = await storage.save_review(self.config, ctx.guild, slug, review)
            await ctx.send(embed=embeds.review_embed(category, review, replaced=replaced))
        finally:
            self._active.discard(session)

    @commands.guild_only()
    @commands.command(name="reviews")
    async def reviews(self, ctx, category_name: str, *, item: str | None = None):
        """Show reviews in a category — all items, or one item's summary.

        Quote multi-word category names, e.g. `[p]reviews "TV Shows" Severance`.
        """
        category = await storage.get_category(self.config, ctx.guild, category_name)
        if category is None:
            await ctx.send(
                f"No category named `{category_name}` exists.",
                allowed_mentions=_NO_MENTIONS,
            )
            return
        slug = storage.slugify(category["name"])
        items = await storage.get_items_in_category(self.config, ctx.guild, slug)

        if item is None:
            if not items:
                await ctx.send(f"No reviews yet in **{category['name']}**.")
                return
            await ctx.send(embed=embeds.item_listing_embed(category, items))
            return

        item_slug = storage.slugify(item)
        groups: dict[str, list[dict]] = {}
        item_display = item
        for per_user in items.values():
            reviews_list = list(per_user.values())
            first = reviews_list[0]
            if storage.slugify(first["item"]) == item_slug:
                item_display = first["item"]
                groups[first["sub_item"]] = reviews_list
        if not groups:
            await ctx.send(
                f"No reviews for `{item}` in **{category['name']}**.",
                allowed_mentions=_NO_MENTIONS,
            )
            return
        await ctx.send(embed=embeds.item_summary_embed(category, item_display, groups))

    def _make_reply_waiter(self, ctx):
        def check(message):
            return message.author == ctx.author and message.channel == ctx.channel

        async def wait_for_reply():
            message = await self.bot.wait_for("message", check=check, timeout=REPLY_TIMEOUT)
            return message.content

        return wait_for_reply

    # -- admin commands -----------------------------------------------------

    @commands.group()
    @commands.guild_only()
    @commands.admin_or_permissions(manage_guild=True)
    async def reviewset(self, ctx):
        """Manage review categories."""

    @reviewset.command(name="addcategory")
    async def reviewset_addcategory(
        self,
        ctx,
        name: str,
        item_label: str,
        sub_item_label: str,
        quality_label: str,
        scale_label: str,
        again_label: str,
    ):
        """Add a review category. Quote each label, e.g.:

        [p]reviewset addcategory "TV Shows" "Name of show" "Season" "Quality" "Entertainment Gotten" "Would I watch it again"
        """
        category = {
            "name": name,
            "item_label": item_label,
            "sub_item_label": sub_item_label,
            "quality_label": quality_label,
            "scale_label": scale_label,
            "again_label": again_label,
        }
        for value in category.values():
            if not value.strip() or len(value) > LABEL_MAX_LEN:
                await ctx.send(
                    "Each name/label must be non-empty and at most "
                    f"{LABEL_MAX_LEN} characters."
                )
                return
        try:
            await storage.add_category(self.config, ctx.guild, category)
        except storage.CategoryExists:
            await ctx.send(f"A category named `{name}` already exists.")
            return
        await ctx.send(f"Category **{name}** created. Review with `[p]review {name}`.")

    @reviewset.command(name="removecategory")
    async def reviewset_removecategory(self, ctx, *, name: str):
        """Remove a category and ALL of its reviews (asks for confirmation)."""
        if await storage.get_category(self.config, ctx.guild, name) is None:
            await ctx.send(f"No category named `{name}` exists.")
            return
        await ctx.send(
            f"This deletes **{name}** and all of its reviews. Type `yes` to confirm."
        )
        try:
            reply = await self.bot.wait_for(
                "message",
                check=lambda m: m.author == ctx.author and m.channel == ctx.channel,
                timeout=CONFIRM_TIMEOUT,
            )
        except asyncio.TimeoutError:
            await ctx.send("Timed out — nothing was removed.")
            return
        if reply.content.strip().casefold() != "yes":
            await ctx.send("Cancelled — nothing was removed.")
            return
        await storage.remove_category(self.config, ctx.guild, name)
        await ctx.send(f"Category **{name}** and its reviews were removed.")

    @reviewset.command(name="list")
    async def reviewset_list(self, ctx):
        """List this server's review categories."""
        categories = await storage.list_categories(self.config, ctx.guild)
        if not categories:
            await ctx.send(
                "There are no review categories yet. "
                "Create one with `[p]reviewset addcategory`."
            )
            return
        await ctx.send(embed=embeds.category_listing_embed(categories))
