"""
The MIT License (MIT)

Copyright (c) 2026-present The rum team

Permission is hereby granted, free of charge, to any person obtaining a
copy of this software and associated documentation files (the "Software"),
to deal in the Software without restriction, including without limitation
the rights to use, copy, modify, merge, publish, distribute, sublicense,
and/or sell copies of the Software, and to permit persons to whom the
Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS
OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
DEALINGS IN THE SOFTWARE.
"""

from types import SimpleNamespace

import pytest

import rum
from rum.ext import commands
from rum.ext.jishaku import Jishaku
from rum.ext.jishaku.core import _evaluate, _strip_codeblock


def _bot():
    return commands.Bot(
        command_prefix="!",
        intents=rum.Intents.default(),
        owner_ids={1},
    )


def test_extension_loads_and_unloads():
    bot = _bot()
    bot.load_extension("rum.ext.jishaku")

    cog = bot.get_cog("Jishaku")
    assert cog is not None
    assert bot.get_command("jishaku") is not None
    assert bot.get_command("jsk py") is not None
    assert bot.get_command("jsk reload") is not None

    bot.unload_extension("rum.ext.jishaku")
    assert bot.get_cog("Jishaku") is None
    assert bot.get_command("jishaku") is None


def test_custom_allowed_ids():
    bot = _bot()
    bot.jishaku_allowed_ids = {42}
    bot.load_extension("rum.ext.jishaku")
    cog = bot.get_cog("Jishaku")
    assert type(cog).__name__ == "Jishaku"
    assert cog.allowed_ids == {42}

    cog.add_allowed_id(99)
    assert 99 in cog.allowed_ids
    cog.remove_allowed_id(99)
    assert 99 not in cog.allowed_ids

    bot.unload_extension("rum.ext.jishaku")


def test_allowed_ids_from_constructor():
    bot = _bot()
    cog = Jishaku(bot, allowed_ids={7, 8})
    assert cog.allowed_ids == {7, 8}


async def test_cog_check_allows_custom_ids():
    bot = _bot()
    cog = Jishaku(bot, allowed_ids={42})

    def ctx(user_id):
        return SimpleNamespace(author=SimpleNamespace(id=user_id))

    assert await cog.cog_check(ctx(1)) is True  # bot owner
    assert await cog.cog_check(ctx(42)) is True  # allowed ID

    with pytest.raises(commands.NotOwner):
        await cog.cog_check(ctx(99))

    bot.jishaku_allowed_ids = {99}
    assert await cog.cog_check(ctx(99)) is True


def test_strip_codeblock():
    assert _strip_codeblock("```py\n1 + 1\n```") == "1 + 1"
    assert _strip_codeblock("```\nprint('hi')\n```") == "print('hi')"
    assert _strip_codeblock("1 + 1") == "1 + 1"


async def test_evaluate_expression_and_statements():
    assert await _evaluate("1 + 1", {}) == "2"
    assert await _evaluate("print('hi')", {}) == "hi"
    assert await _evaluate("x = 2\nprint(x * 3)", {}) == "6"


async def test_evaluate_codeblock_and_async():
    assert await _evaluate("```py\nlen([1, 2, 3])\n```", {}) == "3"

    output = await _evaluate(
        "import asyncio\nawait asyncio.sleep(0)\n'awaited'",
        {},
    )
    assert output == "'awaited'"


async def test_evaluate_shows_errors():
    output = await _evaluate("1 / 0", {})
    assert "ZeroDivisionError" in output
    assert "_evaluate" not in output
