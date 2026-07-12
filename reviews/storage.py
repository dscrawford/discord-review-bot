"""Config schema and access helpers for the Reviews cog."""

from redbot.core import Config

CONFIG_IDENTIFIER = 2026071201


def get_config(cog) -> Config:
    """Create the cog's Config with guild defaults registered."""
    config = Config.get_conf(cog, identifier=CONFIG_IDENTIFIER, force_registration=True)
    register_defaults(config)
    return config


def register_defaults(config: Config) -> None:
    config.register_guild(
        # slug -> {name, item_label, sub_item_label, quality_label, scale_label, again_label}
        categories={},
        # category slug -> item_key -> str(user_id) -> review dict
        reviews={},
    )
