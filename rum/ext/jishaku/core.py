"""
rum.ext.jishaku
~~~~~~~~~~~~~~~

Jishaku-style debug commands built into rum.

Every command is owner-only. Inside ``py`` you can use ``bot``, ``ctx``,
``discord``, ``rum`` and ``commands``.
"""

from __future__ import annotations

import ast
import asyncio
import contextlib
import inspect
import io
import os
import platform
import re
import sys
import textwrap
import time
import traceback
from pathlib import Path
from collections.abc import Iterable
from typing import Any

import discord
import rum
from rum.ext import commands
from rum.ext.commands import Context

__all__ = ("Jishaku",)

_CODEBLOCK_RE = re.compile(
    r"^```(?:py|python)?[ \t]*\n(.*?)\n?```$", re.DOTALL | re.IGNORECASE
)
_START_TIME = time.monotonic()
_SHELL_TIMEOUT = 30.0
_MAX_OUTPUT = 1900


def _strip_codeblock(text: str) -> str:
    """Remove a surrounding markdown code block, if present."""
    text = text.strip()
    match = _CODEBLOCK_RE.match(text)
    if match:
        return textwrap.dedent(match.group(1))
    return textwrap.dedent(text)


def _clean_traceback(exc: Exception) -> str:
    """Format a traceback without the frames from this file."""
    tb = exc.__traceback__
    filename = __file__
    while tb is not None and os.path.abspath(tb.tb_frame.f_code.co_filename) == filename:
        tb = tb.tb_next
    return "".join(traceback.format_exception(type(exc), exc, tb))


async def _evaluate(code: str, env: dict[str, Any]) -> str:
    """Run Python code and return its output (stdout plus the final value)."""
    code = _strip_codeblock(code)
    output = io.StringIO()
    result: Any = None
    flags = ast.PyCF_ALLOW_TOP_LEVEL_AWAIT
    try:
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            try:
                tree = ast.parse(code, "<jishaku>", mode="eval")
            except SyntaxError:
                tree = None
            if tree is not None:
                result = eval(compile(tree, "<jishaku>", "eval", flags=flags), env)
                if inspect.isawaitable(result):
                    result = await result
            else:
                module = ast.parse(code, "<jishaku>", mode="exec")
                body = module.body
                last = None
                # A trailing expression statement becomes the result, like
                # the interactive interpreter.
                if body and isinstance(body[-1], ast.Expr):
                    last = body.pop()
                if body:
                    compiled = compile(module, "<jishaku>", "exec", flags=flags)
                    value = eval(compiled, env)
                    if inspect.isawaitable(value):
                        await value
                if last is not None:
                    compiled = compile(
                        ast.Expression(body=last.value),
                        "<jishaku>",
                        "eval",
                        flags=flags,
                    )
                    result = eval(compiled, env)
                    if inspect.isawaitable(result):
                        result = await result
    except Exception as exc:
        return _clean_traceback(exc).rstrip()

    text = output.getvalue()
    if result is not None:
        if text and not text.endswith("\n"):
            text += "\n"
        text += repr(result)
    if not text.strip():
        text = "(no output)"
    return text.rstrip()


def _format_uptime(seconds: float) -> str:
    seconds = int(seconds)
    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    if days:
        return f"{days}d {hours}h {minutes}m {seconds}s"
    if hours:
        return f"{hours}h {minutes}m {seconds}s"
    if minutes:
        return f"{minutes}m {seconds}s"
    return f"{seconds}s"


class Jishaku(commands.Cog, name="Jishaku"):
    """A built-in set of Jishaku-style debug commands.

    Load it as an extension:

    .. code-block:: python3

        bot.load_extension("rum.ext.jishaku")

    All commands are restricted to the bot owner and any custom user IDs in
    ``allowed_ids`` (or ``bot.jishaku_allowed_ids``).
    """

    def __init__(
        self,
        bot: commands.Bot,
        *,
        allowed_ids: Iterable[int] | None = None,
    ) -> None:
        self.bot = bot
        # Extra user IDs that may use the commands, in addition to the bot owners.
        self.allowed_ids: set[int] = set(allowed_ids or ())
        bot_ids = getattr(bot, "jishaku_allowed_ids", None)
        if bot_ids:
            self.allowed_ids.update(bot_ids)

    def add_allowed_id(self, user_id: int) -> None:
        """Allow ``user_id`` to use the jishaku commands."""
        self.allowed_ids.add(int(user_id))

    def remove_allowed_id(self, user_id: int) -> None:
        """Stop allowing ``user_id`` to use the jishaku commands."""
        self.allowed_ids.discard(int(user_id))

    async def cog_check(self, ctx: Context) -> bool:
        if await self.bot.is_owner(ctx.author):
            return True
        if ctx.author.id in self.allowed_ids:
            return True
        bot_ids = getattr(self.bot, "jishaku_allowed_ids", None)
        if bot_ids and ctx.author.id in bot_ids:
            return True
        raise commands.NotOwner(
            "Only the bot owner or an allowed user ID can use jishaku commands."
        )

    # helpers

    def _env(self, ctx: Context) -> dict[str, Any]:
        return {
            "__name__": "__jishaku__",
            "bot": self.bot,
            "ctx": ctx,
            "discord": discord,
            "rum": rum,
            "commands": commands,
            "asyncio": asyncio,
            "os": os,
            "sys": sys,
            "time": time,
            "inspect": inspect,
        }

    async def _send_codeblock(
        self, ctx: Context, content: str, language: str = ""
    ) -> None:
        content = content.rstrip() or "(no output)"
        fence = "```"
        while fence in content:
            fence += "`"
        limit = _MAX_OUTPUT - len(fence) * 2 - len(language) - 2
        if len(content) > limit:
            content = content[:limit] + "\n... (truncated)"
        await ctx.send(f"{fence}{language}\n{content}\n{fence}")

    # commands

    @commands.group(
        name="jishaku",
        aliases=("jsk",),
        invoke_without_command=True,
    )
    @commands.is_owner()
    async def jishaku(self, ctx: Context) -> None:
        """Jishaku-style debug commands.

        Use `jsk py <code>` to run Python, `jsk help` or `jsk` to see the
        list of subcommands.
        """
        lines = [f"{ctx.clean_prefix}jsk <command>", ""]
        for command in sorted(self.jishaku.commands, key=lambda c: c.name):
            aliases = f" (aliases: {', '.join(command.aliases)})" if command.aliases else ""
            summary = command.short_doc or ""
            lines.append(f"{command.name}{aliases} \u2014 {summary}")
        await self._send_codeblock(ctx, "\n".join(lines))

    @jishaku.command(name="py", aliases=("python", "eval"))
    async def py(self, ctx: Context, *, code: str) -> None:
        """Run Python code and show the output.

        A surrounding markdown code block is accepted.
        """
        output = await _evaluate(code, self._env(ctx))
        await self._send_codeblock(ctx, output, "python")

    @jishaku.command(name="py_inspect", aliases=("inspect",))
    async def py_inspect(self, ctx: Context, *, expression: str) -> None:
        """Inspect a Python object: its type, value, signature and source."""
        env = self._env(ctx)
        try:
            obj = eval(
                _strip_codeblock(expression),
                env,
                flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT,
            )
            if inspect.isawaitable(obj):
                obj = await obj
        except Exception as exc:
            await self._send_codeblock(ctx, _clean_traceback(exc), "python")
            return

        lines = [f"type: {type(obj)!r}", f"repr: {obj!r}"]
        if callable(obj):
            try:
                lines.append(f"signature: {inspect.signature(obj)}")
            except (TypeError, ValueError):
                pass
        doc = inspect.getdoc(obj)
        if doc:
            lines += ["", "doc:", textwrap.dedent(doc)]
        try:
            lines += ["", "source:", inspect.getsource(obj)]
        except (OSError, TypeError):
            pass
        await self._send_codeblock(ctx, "\n".join(lines), "python")

    @jishaku.command(name="shell", aliases=("sh", "bash"))
    async def shell(self, ctx: Context, *, command: str) -> None:
        """Run a shell command and show its output."""
        process = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        try:
            stdout, _ = await asyncio.wait_for(
                process.communicate(), timeout=_SHELL_TIMEOUT
            )
        except asyncio.TimeoutError:
            process.kill()
            await process.communicate()
            output = f"(command timed out after {int(_SHELL_TIMEOUT)} seconds)"
        else:
            output = stdout.decode("utf-8", "replace") or "(no output)"
        await self._send_codeblock(ctx, output, "sh")

    @jishaku.command(name="load")
    async def load(self, ctx: Context, *extensions: str) -> None:
        """Load one or more extensions."""
        if not extensions:
            await ctx.send(f"Usage: {ctx.clean_prefix}jsk load <extension> [...]")
            return
        lines = []
        for extension in extensions:
            try:
                self.bot.load_extension(extension)
            except Exception as exc:
                lines.append(f"[error] {extension}: {type(exc).__name__}: {exc}")
            else:
                lines.append(f"[ok] {extension}")
        await self._send_codeblock(ctx, "\n".join(lines))

    @jishaku.command(name="unload")
    async def unload(self, ctx: Context, *extensions: str) -> None:
        """Unload one or more extensions."""
        if not extensions:
            await ctx.send(f"Usage: {ctx.clean_prefix}jsk unload <extension> [...]")
            return
        lines = []
        for extension in extensions:
            try:
                self.bot.unload_extension(extension)
            except Exception as exc:
                lines.append(f"[error] {extension}: {type(exc).__name__}: {exc}")
            else:
                lines.append(f"[ok] {extension}")
        await self._send_codeblock(ctx, "\n".join(lines))

    @jishaku.command(name="reload")
    async def reload(self, ctx: Context, *extensions: str) -> None:
        """Reload one or more extensions."""
        if not extensions:
            await ctx.send(f"Usage: {ctx.clean_prefix}jsk reload <extension> [...]")
            return
        lines = []
        for extension in extensions:
            try:
                self.bot.reload_extension(extension)
            except Exception as exc:
                lines.append(f"[error] {extension}: {type(exc).__name__}: {exc}")
            else:
                lines.append(f"[ok] {extension}")
        await self._send_codeblock(ctx, "\n".join(lines))

    @jishaku.command(name="extensions", aliases=("ext",))
    async def extensions_list(self, ctx: Context) -> None:
        """List the loaded extensions."""
        names = sorted(self.bot.extensions)
        text = "\n".join(names) if names else "(no extensions loaded)"
        await self._send_codeblock(ctx, text)

    @jishaku.command(name="debug")
    async def debug(self, ctx: Context) -> None:
        """Show debug information about the bot and its environment."""
        lines = [
            f"Python: {platform.python_version()} ({platform.python_implementation()})",
            f"rum: {rum.__version__}",
            f"Platform: {platform.platform()}",
            f"PID: {os.getpid()}",
            f"Uptime: {_format_uptime(time.monotonic() - _START_TIME)}",
            f"Latency: {self.bot.latency * 1000:.2f} ms",
            f"Guilds: {len(self.bot.guilds)}",
            f"Extensions: {len(self.bot.extensions)}",
            f"Commands: {len(self.bot.commands)}",
            f"Tasks: {len(asyncio.all_tasks())}",
        ]
        try:
            import resource
        except ImportError:
            pass
        else:
            usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            # ru_maxrss is in bytes on macOS and kilobytes elsewhere.
            megabytes = usage / (1024 * 1024) if sys.platform == "darwin" else usage / 1024
            lines.append(f"Memory (peak RSS): {megabytes:.1f} MiB")
        await self._send_codeblock(ctx, "\n".join(lines))

    @jishaku.command(name="latency", aliases=("ping",))
    async def latency(self, ctx: Context) -> None:
        """Show the gateway latency and the round-trip time."""
        start = time.perf_counter()
        message = await ctx.send("Pinging...")
        round_trip = (time.perf_counter() - start) * 1000
        await message.edit(
            content=(
                f"Gateway: {self.bot.latency * 1000:.2f} ms\n"
                f"Round-trip: {round_trip:.2f} ms"
            )
        )

    @jishaku.command(name="tasks")
    async def tasks(self, ctx: Context) -> None:
        """List the running asyncio tasks."""
        current = asyncio.current_task()
        items = []
        for task in asyncio.all_tasks():
            if task is current or task.done():
                continue
            items.append(repr(task))
        text = "\n".join(sorted(items)) if items else "(no running tasks)"
        await self._send_codeblock(ctx, text)

    @jishaku.command(name="cat")
    async def cat(self, ctx: Context, *, target: str) -> None:
        """Show the source code of a command, cog, or file."""
        target = target.strip()
        if not target:
            await ctx.send(f"Usage: {ctx.clean_prefix}jsk cat <command|cog|path>")
            return

        source: str | None = None
        language = ""
        command = self.bot.get_command(target)
        cog = self.bot.get_cog(target) if command is None else None
        if isinstance(command, commands.Command):
            source = inspect.getsource(command.callback)
            language = "python"
        elif cog is not None:
            source = inspect.getsource(type(cog))
            language = "python"
        else:
            path = Path(target).expanduser()
            if not path.is_absolute():
                path = Path.cwd() / path
            if path.is_file():
                try:
                    source = path.read_text(encoding="utf-8", errors="replace")
                except OSError as exc:
                    source = f"Could not read {path}: {exc}"
                language = path.suffix.lstrip(".") if path.suffix else ""
            else:
                await ctx.send(f"No such command, cog, or file: {target}")
                return

        await self._send_codeblock(ctx, source, language)

    @jishaku.command(name="shutdown", aliases=("logout", "close"))
    async def shutdown(self, ctx: Context) -> None:
        """Log the bot out and stop it."""
        await ctx.send("Shutting down.")
        await self.bot.close()
