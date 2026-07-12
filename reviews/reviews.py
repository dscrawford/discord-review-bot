"""The Reviews cog: admin-defined review categories + guided review wizard."""

from redbot.core import commands

from . import storage


class Reviews(commands.Cog):
    """Review anything with admin-defined categories."""

    def __init__(self, bot):
        self.bot = bot
        self.config = storage.get_config(self)
