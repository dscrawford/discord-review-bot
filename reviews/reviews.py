"""The Reviews cog: admin-defined review categories + guided review wizard."""

import asyncio

from redbot.core import commands

from . import embeds, storage

CONFIRM_TIMEOUT = 30


class Reviews(commands.Cog):
    """Review anything with admin-defined categories."""

    def __init__(self, bot):
        self.bot = bot
        self.config = storage.get_config(self)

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
