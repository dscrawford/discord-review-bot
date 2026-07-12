from .reviews import Reviews


async def setup(bot):
    await bot.add_cog(Reviews(bot))
