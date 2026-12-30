"""
jishaku.cog
~~~~~~~~~~~~

The Jishaku debugging and diagnostics cog implementation.

:copyright: (c) 2021 Devon (scarletcafe) R
:license: MIT, see LICENSE for more details.

"""

import inspect

from discord.ext import commands

from rum.ext.jishaku.features.baseclass import Feature
from rum.ext.jishaku.features.filesystem import FilesystemFeature
from rum.ext.jishaku.features.guild import GuildFeature
from rum.ext.jishaku.features.invocation import InvocationFeature
from rum.ext.jishaku.features.management import ManagementFeature
from rum.ext.jishaku.features.python import PythonFeature
from rum.ext.jishaku.features.root_command import RootCommand
from rum.ext.jishaku.features.shell import ShellFeature
from rum.ext.jishaku.features.sql import SQLFeature

__all__ = (
    "OPTIONAL_FEATURES",
    "STANDARD_FEATURES",
    "Jishaku",
    "setup",
    "teardown",
)

STANDARD_FEATURES = (GuildFeature, FilesystemFeature, InvocationFeature, ShellFeature, SQLFeature, PythonFeature, ManagementFeature, RootCommand)

OPTIONAL_FEATURES: list[type[Feature]] = []

try:
    from rum.ext.jishaku.features.voice import VoiceFeature
except (ImportError, RuntimeError):
    pass
else:
    OPTIONAL_FEATURES.insert(0, VoiceFeature)

try:
    from rum.ext.jishaku.features.youtube import YouTubeFeature
except (ImportError, RuntimeError):
    pass
else:
    OPTIONAL_FEATURES.insert(0, YouTubeFeature)


class Jishaku(*OPTIONAL_FEATURES, *STANDARD_FEATURES):  # type: ignore  # pylint: disable=too-few-public-methods
    """
    The frontend subclass that mixes in to form the final Jishaku cog.
    """

    def __init__(self, *args, allowed_ids=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Extra user IDs that may use the commands, in addition to the bot owners.
        self.allowed_ids: set[int] = set(allowed_ids or ())
        bot_ids = getattr(self.bot, "jishaku_allowed_ids", None)
        if bot_ids:
            self.allowed_ids.update(bot_ids)

    def add_allowed_id(self, user_id: int) -> None:
        """Allow ``user_id`` to use the jishaku commands."""
        self.allowed_ids.add(int(user_id))

    def remove_allowed_id(self, user_id: int) -> None:
        """Stop allowing ``user_id`` to use the jishaku commands."""
        self.allowed_ids.discard(int(user_id))


async def async_setup(bot: commands.Bot):
    """
    The async setup function defining the rum.ext.jishaku.cog and jishaku extensions.
    """

    allowed = getattr(bot, "jishaku_allowed_ids", None)
    await bot.add_cog(Jishaku(bot=bot, allowed_ids=allowed))  # type: ignore


def setup(bot: commands.Bot):  # pylint: disable=inconsistent-return-statements
    """
    The setup function defining the rum.ext.jishaku.cog and jishaku extensions.
    """

    if inspect.iscoroutinefunction(bot.add_cog):
        return async_setup(bot)

    allowed = getattr(bot, "jishaku_allowed_ids", None)
    bot.add_cog(Jishaku(bot=bot, allowed_ids=allowed))  # type: ignore[reportUnusedCoroutine]


def teardown(bot: commands.Bot):
    """
    Remove the rum.ext.jishaku.cog from the bot.
    """

    cog = bot.get_cog(Jishaku.__name__)
    if cog is not None:
        bot.remove_cog(cog.qualified_name)
