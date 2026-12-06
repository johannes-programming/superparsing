from __future__ import annotations

__all__: list[str] = ["SuperParser", "SuperParserError"]

import sys
from abc import ABC, abstractmethod
from getopt import GetoptError, getopt
from importlib import metadata
from types import NotImplementedType as NIT
from typing import TYPE_CHECKING, Any, Self

from datarepr import datarepr

if TYPE_CHECKING:
    from collections import abc


class SuperParserError(Exception):
    pass


class Flag(ABC):
    __slots__ = ()

    @abstractmethod
    def apply(self: Self, /, parser: SuperParser) -> str:
        "Apply to parser."

    @property
    @abstractmethod
    def help(self: Self, /) -> str:
        """Explain the flag."""

    @property
    @abstractmethod
    def opts(self: Self, /) -> tuple[str, ...]:
        """..."""


class HelpFlag(Flag):
    __slots__ = ("_help", "_opts")

    def __hash__(self: Self, /) -> int:
        return hash((self._help, self._opts))

    def __init__(
        self: Self,
        other: HelpFlag | NIT = NotImplemented,
        /,
        *,
        help: object | NIT = NotImplemented,
        opts: abc.Iterable[object] | NIT = NotImplemented,
    ) -> None:
        self._help: str = "Print this message and return."
        self._opts: tuple[str, ...] = ("-h", "--help")
        if not isinstance(other, NIT):
            self._help = other.help
            self._opts = other.opts
        if not isinstance(help, NIT):
            self._help = str(help)
        if not isinstance(opts, NIT):
            self._opts = tuple(map(str, opts))

    def __repr__(self: Self, /) -> str:
        return datarepr(
            type(self).__name__,
            help=self.help,
            opts=self.opts,
        )

    def apply(self: Self, /, parser: SuperParser) -> str:
        "Apply to parser."
        lines: list[str]
        lines = list()
        lines.append(parser.usage())
        lines.append(indent(parser.description, spaces=0).rstrip())
        lines.append(parser.flags_help())
        lines.append(parser.subs_help())
        lines = list(filter(lambda x: x, lines))
        return "\n\n".join(lines)

    def copy(self: Self, /) -> Self:
        return type(self)(self)

    @property
    def help(self: Self, /) -> str:
        """Explain the flag."""
        return self._help

    @property
    def opts(self: Self, /) -> tuple[str, ...]:
        """..."""
        return self._opts


class VersionFlag(Flag):
    __slots__ = ("_help", "_opts", "_text")

    def __hash__(self: Self, /) -> int:
        return hash((self._help, self._opts, self._text))

    def __init__(
        self: Self,
        other: VersionFlag | NIT = NotImplemented,
        /,
        *,
        help: object = NotImplemented,
        opts: abc.Iterable[object] | NIT = NotImplemented,
        text: object = NotImplemented,
    ) -> None:
        self._help: str = "Print the version and return."
        self._opts: tuple[str, ...] = ("-V", "--version")
        self._text: str = "%(prog)s, %(version)s"
        if not isinstance(other, NIT):
            self._help = other.help
            self._opts = other.opts
            self._text = other.text
        if not isinstance(help, NIT):
            self._help = str(help)
        if not isinstance(opts, NIT):
            self._opts = tuple(map(str, opts))
        if not isinstance(text, NIT):
            self._text = str(text)

    def __repr__(self: Self, /) -> str:
        return datarepr(
            type(self).__name__,
            help=self.help,
            opts=self.opts,
            text=self.text,
        )

    def apply(self: Self, /, parser: SuperParser) -> str:
        "Apply to parser."
        ans: str
        ans = self.text % dict(
            prog=parser.prog,
            version=parser.version,
        )
        return indent(ans, spaces=0).rstrip()

    def copy(self: Self, /) -> Self:
        return type(self)(self)

    @property
    def help(self: Self, /) -> str:
        """Explain the flag."""
        return self._help

    @property
    def opts(self: Self, /) -> tuple[str, ...]:
        """..."""
        return self._opts

    @property
    def text(self: Self, /) -> str:
        """..."""
        return self._text


class Sub:
    __slots__ = (
        "_aliases",
        "_help",
        "_name",
    )

    def __hash__(self: Self, /) -> int:
        return hash((self._aliases, self._help, self._name))

    def __init__(
        self: Self,
        other: Sub | NIT = NotImplemented,
        /,
        *,
        aliases: abc.Iterable[object] | NIT = NotImplemented,
        help: object = NotImplemented,
        name: object = NotImplemented,
    ) -> None:
        self._aliases: tuple[str, ...] = ()
        self._name: str = ""
        self._help: str = ""
        if not isinstance(other, NIT):
            self._aliases = other.aliases
            self._help = other.help
            self._name = other.name
        if not isinstance(aliases, NIT):
            self._aliases = tuple(map(str, aliases))
        if not isinstance(help, NIT):
            self._help = str(help)
        if not isinstance(name, NIT):
            self._name = str(name)

    def __repr__(self: Self, /) -> str:
        return datarepr(
            type(self).__name__,
            aliases=self.aliases,
            help=self.help,
            name=self.name,
        )

    @property
    def aliases(self: Self, /) -> tuple[str, ...]:
        return self._aliases

    def copy(self: Self, /) -> Self:
        return type(self)(self)

    @property
    def help(self: Self, /) -> str:
        return self._help

    @property
    def name(self: Self, /) -> str:
        return self._name


class SuperParser:
    __slots__ = (
        "_description",
        "_help_flag",
        "_prog",
        "_sub_name",
        "_subs",
        "_version",
        "_version_flag",
    )

    def __init__(
        self: Self,
        other: SuperParser | NIT = NotImplemented,
        /,
        *,
        description: object = NotImplemented,
        help_flag: HelpFlag | NIT = NotImplemented,
        prog: object = NotImplemented,
        sub_name: object = NotImplemented,
        subs: tuple[Sub, ...] | NIT = NotImplemented,
        version: object = NotImplemented,
        version_flag: VersionFlag | NIT = NotImplemented,
    ) -> None:
        self._help_flag: HelpFlag
        self._version_flag: VersionFlag
        self._sub_name: str
        self._subs: tuple[Sub, ...]
        self._description: str
        self._prog: str
        self._version: str
        self._help_flag = HelpFlag()
        self._version_flag = VersionFlag()
        self._sub_name = "subparser"
        self._subs = ()
        self._description = ""
        self.prog = None
        if not isinstance(other, NIT):
            self.help_flag = other.help_flag
            self.version_flag = other.version_flag
            self.sub_name = other.sub_name
            self.subs = other.subs
            self.description = other.description
            self.prog = other.prog
        self.help_flag = help_flag
        self.version_flag = version_flag
        self.sub_name = sub_name
        self.subs = subs
        self.description = description
        self.prog = prog
        # version depends on prog
        self.version = None
        if not isinstance(other, NIT):
            self.version = other.version
        self.version = version

    def __repr__(self: Self, /) -> str:
        return datarepr(
            type(self).__name__,
            description=self.description,
            help_flag=self.help_flag,
            prog=self.prog,
            sub_name=self.sub_name,
            subs=self.subs,
            version=self.version,
            version_flag=self.version_flag,
        )

    def add_sub(self: Self, /, **kwargs: Any) -> Sub:
        self.subs = (*self.subs, Sub(**kwargs))
        return self.subs[-1]

    def copy(self: Self, /) -> Self:
        return type(self)(self)

    @property
    def description(self: Self, /) -> str:
        return self._description

    @description.setter
    def description(self: Self, value: object, /) -> None:
        if not isinstance(value, NIT):
            self._description = str(value)

    def edit_help_flag(
        self: Self,
        /,
        **kwargs: Any,
    ) -> None:
        self.help_flag = HelpFlag(self.help_flag, **kwargs)

    def edit_version_flag(
        self: Self,
        /,
        **kwargs: Any,
    ) -> None:
        self.version_flag = VersionFlag(self.version_flag, **kwargs)

    def flags_help(self: Self, /) -> str:
        ans: str
        flag: Flag
        ans = ""
        for flag in (self.help_flag, self.version_flag):
            if not flag.opts:
                continue
            ans += "\n"
            ans += indent(", ".join(flag.opts), spaces=2)
            ans += indent(flag.help, spaces=4)
            ans = ans.rstrip()
        if ans:
            return "flags:" + ans
        return ""

    @property
    def help_flag(self: Self, /) -> HelpFlag:
        return self._help_flag

    @help_flag.setter
    def help_flag(self: Self, value: HelpFlag | NIT, /) -> None:
        if not isinstance(value, NIT):
            self._help_flag = value

    def parse_args(
        self: Self, /, args: abc.Iterable[str] | None = None
    ) -> list[str]:
        flag: Flag
        longopts: list[str]
        opt: str
        optionals: list[tuple[str, str]]
        positionals: list[str]
        shortopts: str
        sub: Sub
        shortopts = ""
        longopts = []
        for opt in self.help_flag.opts + self.version_flag.opts:
            if opt.startswith("--"):
                longopts.append(opt[2:].split("=")[0])
                continue
            if opt.startswith("-") and len(opt) == 2:
                shortopts += opt[1]
        try:
            optionals, positionals = getopt(
                sys.argv[1:] if args is None else list(args),
                shortopts,
                longopts,
            )
        except GetoptError:
            raise SuperParserError("Error in getopt!")
        for flag in (self.help_flag, self.version_flag):
            if not optionals:
                break
            if optionals[0][0] in (x.split("=")[0] for x in flag.opts):
                print(flag.apply(self))
                return []
        if not positionals:
            raise SuperParserError(f"Flag or {self.sub_name} required!")
        for sub in self.subs:
            if positionals[0] == sub.name:
                return positionals
        for sub in self.subs:
            if positionals[0] in sub.aliases:
                positionals[0] = sub.name
                return positionals
        raise SuperParserError(f"Unknown {self.sub_name} {positionals[0]!r}!")

    @property
    def prog(self: Self, /) -> str:
        return self._prog

    @prog.setter
    def prog(self: Self, value: object, /) -> None:
        if not isinstance(value, NIT):
            self._prog = sys.argv[0] if value is None else str(value)

    @property
    def sub_name(self: Self, /) -> str:
        return self._sub_name

    @sub_name.setter
    def sub_name(self: Self, value: object, /) -> None:
        if not isinstance(value, NIT):
            self._sub_name = str(value)

    @property
    def subs(self: Self, /) -> tuple[Sub, ...]:
        return self._subs

    @subs.setter
    def subs(self: Self, value: abc.Iterable[Sub] | NIT, /) -> None:
        if not isinstance(value, NIT):
            self._subs = tuple(value)

    def subs_help(self: Self, /) -> str:
        ans: str
        sub: Sub
        if not self.subs:
            return ""
        ans = self.sub_name
        for sub in self.subs:
            ans += "\n"
            ans += indent(sub.name, spaces=2)
            if sub.aliases:
                ans = ans[:-1] + f" ({', '.join(sub.aliases)})" + "\n"
            ans += indent(sub.help, spaces=4)
            ans = ans.rstrip()
        return ans

    def usage(self: Self, /) -> str:
        opt: str
        opts: list[str]
        words: list[str]
        opts = list()
        for opt in (*self.help_flag.opts, *self.version_flag.opts):
            if not opt.startswith("-"):
                continue
            if len(opt) != 2 and not opt.startswith("--"):
                continue
            if opt not in opts:
                opts.append(opt)
        words = ["usage:", self.prog]
        if opts:
            words.append(f"[{'|'.join(opts)}]")
        if self.subs:
            words.append(self.sub_name)
        words.append("...")
        return indent(" ".join(words), spaces=0).rstrip()

    @property
    def version(self: Self, /) -> str:
        return self._version

    @version.setter
    def version(self: Self, value: object, /) -> None:
        if isinstance(value, NIT):
            return
        if value is not None:
            self._version = str(value)
            return
        try:
            self._version = metadata.version(self.prog)
        except Exception:
            self._version = "unversioned"

    @property
    def version_flag(self: Self, /) -> VersionFlag:
        return self._version_flag

    @version_flag.setter
    def version_flag(self: Self, value: VersionFlag | NIT, /) -> None:
        if not isinstance(value, NIT):
            self._version_flag = value


def indent(text: str, /, *, spaces: int) -> str:
    ans: str
    line: str
    ans = ""
    for line in text.splitlines():
        ans += (" " * spaces + line).rstrip()
        ans += "\n"
    return ans
