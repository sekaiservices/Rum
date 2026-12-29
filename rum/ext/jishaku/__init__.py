"""
rum.ext.jishaku
~~~~~~~~~~~~~~~

Jishaku-style debug commands built into rum.

Load the extension on a :class:`rum.ext.commands.Bot`, then use the
``jishaku`` (alias ``jsk``) command group:

.. code-block:: python3

    bot.load_extension("rum.ext.jishaku")

Every command is restricted to the bot owner and any custom user IDs in
``bot.jishaku_allowed_ids``.
"""

from .core import Jishaku

__all__ = (
    "Jishaku",
    "setup",
    "teardown",
)


def setup(bot) -> None:
    """Load the Jishaku cog on ``bot``.

    Set ``bot.jishaku_allowed_ids`` to an iterable of user IDs to let those
    users run the commands too.
    """
    allowed = getattr(bot, "jishaku_allowed_ids", None)
    bot.add_cog(Jishaku(bot, allowed_ids=allowed))


def teardown(bot) -> None:
    """Remove the Jishaku cog from ``bot``."""
    cog = bot.get_cog(Jishaku.__name__)
    if cog is not None:
        bot.remove_cog(cog.qualified_name)
