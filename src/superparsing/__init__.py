from __future__ import annotations

__all__: list[str] = ["SuperParser", "SuperParserError"]

import dataclasses
import sys
from abc import ABC, abstractmethod
from getopt import GetoptError, getopt
from typing import TYPE_CHECKING, Any, Self

if TYPE_CHECKING:
    from collections import abc


class SuperParserError(Exception):
    pass


class Flag(ABC):
    help: str
    opts: tuple[str, ...]

    @abstractmethod
    def apply(self: Self, /, parser: SuperParser) -> str:
        "Apply to parser."


@dataclasses.dataclass(frozen=True)
class HelpFlag(Flag):
    help: str = ""
    opts: tuple[str, ...] = ()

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


@dataclasses.dataclass(frozen=True)
class VersionFlag(Flag):
    help: str = ""
    opts: tuple[str, ...] = ()
    text: str = "%(prog)s, %(version)s"

    def apply(self: Self, /, parser: SuperParser) -> str:
        "Apply to parser."
        ans: str
        ans = self.text % dict(
            prog=parser.prog,
            version=parser.version,
        )
        return indent(ans, spaces=0).rstrip()


@dataclasses.dataclass(frozen=True)
class Sub:
    name: str
    aliases: tuple[str, ...] = ()
    help: str = ""


@dataclasses.dataclass
class SuperParser:
    description: str = ""
    prog: str = dataclasses.field(default_factory=lambda: sys.argv[0])
    sub_name: str = "subparser"
    subs: tuple[Sub, ...] = ()
    help_flag: HelpFlag = HelpFlag()
    version: str = "unversioned"
    version_flag: VersionFlag = VersionFlag()

    def add_sub(self: Self, /, **kwargs: Any) -> Sub:
        self.subs = (*self.subs, Sub(**kwargs))
        return self.subs[-1]

    def edit_help_flag(
        self: Self,
        /,
        **kwargs: Any,
    ) -> None:
        data: dict[str, Any]
        data = dataclasses.asdict(self.help_flag)
        data |= kwargs
        self.help_flag = HelpFlag(**data)

    def edit_version_flag(
        self: Self,
        /,
        **kwargs: Any,
    ) -> None:
        data: dict[str, Any]
        data = dataclasses.asdict(self.version_flag)
        data |= kwargs
        self.version_flag = VersionFlag(**data)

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

    def infer_prog(self: Self, /) -> str:
        self.prog = sys.argv[0]
        return self.prog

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
            if flag is None:
                continue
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


def indent(text: str, /, *, spaces: int) -> str:
    ans: str
    line: str
    ans = ""
    for line in text.splitlines():
        ans += (" " * spaces + line).rstrip()
        ans += "\n"
    return ans
