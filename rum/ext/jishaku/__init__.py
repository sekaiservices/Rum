"""
jishaku
~~~~~~~

A discord.py extension including useful tools for bot development and debugging.

:copyright: (c) 2024 Devon (scarletcafe) R
:license: MIT, see LICENSE for more details.

"""

from rum.ext.jishaku.cog import OPTIONAL_FEATURES, STANDARD_FEATURES, Jishaku, setup, teardown
from rum.ext.jishaku.features.baseclass import Feature
from rum.ext.jishaku.flags import Flags
from rum.ext.jishaku.meta import *

__all__ = (
    'OPTIONAL_FEATURES',
    'STANDARD_FEATURES',
    'Feature',
    'Flags',
    'Jishaku',
    'setup',
    'teardown',
)
