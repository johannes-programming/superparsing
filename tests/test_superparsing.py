from __future__ import annotations

__all__: list[str] = ["TestSuperParser"]

import io
import sys
import unittest
from contextlib import redirect_stdout
from importlib import metadata
from typing import Any, Self
from unittest.mock import patch

from superparsing import Sub, SuperParser, SuperParserError


class TestSuperParser(unittest.TestCase):
    def setUp(self: Self, /) -> None:
        self.parser = SuperParser(
            prog="demo",
            version="1.2.3",
            description="Example command-line tool.",
            sub_name="command",
        )
        self.run_sub = self.parser.add_sub(
            name="run", aliases=("r", "execute"), help="Run the tool."
        )
        self.parser.add_sub(name="stop", help="Stop the tool.")

    def assert_parse(
        self: Self, /, args: list[str], expected: list[str], output: str = ""
    ) -> None:
        result: list[str]
        stream: io.StringIO
        stream = io.StringIO()
        with redirect_stdout(stream):
            result = self.parser.parse_args(args)
        self.assertEqual(result, expected)
        self.assertEqual(stream.getvalue(), output)

    def assert_parse_error(
        self: Self, /, args: list[str], message: str
    ) -> None:
        caught: Any
        stream: io.StringIO
        stream = io.StringIO()
        with redirect_stdout(stream):
            with self.assertRaises(SuperParserError) as caught:
                self.parser.parse_args(args)
        self.assertEqual(str(caught.exception), message)
        self.assertEqual(stream.getvalue(), "")

    def test_defaults(self: Self, /) -> None:
        get: Any
        parser: SuperParser
        with (
            patch.object(sys, "argv", ["example"]),
            patch("superparsing.metadata.version", return_value="2.0") as get,
        ):
            parser = SuperParser()
        get.assert_called_once_with("example")
        self.assertEqual(parser.prog, "example")
        self.assertEqual(parser.version, "2.0")
        self.assertEqual(parser.description, "")
        self.assertEqual(parser.sub_name, "subparser")
        self.assertEqual(parser.subs, ())
        self.assertEqual(parser.help_flag.opts, ("-h", "--help"))
        self.assertEqual(parser.version_flag.opts, ("-V", "--version"))
        self.assertEqual(
            parser.usage(), "usage: example [-h|--help|-V|--version] ..."
        )
        self.assertEqual(parser.subs_help(), "")

    def test_uninstalled_program_version(self: Self, /) -> None:
        parser: SuperParser
        with patch(
            "superparsing.metadata.version",
            side_effect=metadata.PackageNotFoundError("missing"),
        ):
            parser = SuperParser(prog="missing")
        self.assertEqual(parser.version, "unversioned")

    def test_version_setter(self: Self, /) -> None:
        get: Any
        self.parser.version = 42
        self.assertEqual(self.parser.version, "42")
        with patch("superparsing.metadata.version", return_value="3.0") as get:
            self.parser.version = None
        get.assert_called_once_with("demo")
        self.assertEqual(self.parser.version, "3.0")

    def test_string_coercion(self: Self, /) -> None:
        parser: SuperParser
        parser = SuperParser(
            prog=123, version=456, description=789, sub_name=10
        )
        self.assertEqual(parser.prog, "123")
        self.assertEqual(parser.version, "456")
        self.assertEqual(parser.description, "789")
        self.assertEqual(parser.sub_name, "10")
        with patch.object(sys, "argv", ["script.py"]):
            parser.prog = None
        self.assertEqual(parser.prog, "script.py")

    def test_add_sub(self: Self, /) -> None:
        sub: Sub
        self.assertIs(self.parser.subs[0], self.run_sub)
        self.assertEqual(self.run_sub.name, "run")
        self.assertEqual(self.run_sub.aliases, ("r", "execute"))
        self.assertEqual(self.run_sub.help, "Run the tool.")
        sub = self.parser.add_sub(name=123, aliases=[1, 2], help=456)
        self.assertEqual(
            (sub.name, sub.aliases, sub.help), ("123", ("1", "2"), "456")
        )
        self.assertIs(self.parser.subs[-1], sub)
        self.assertIsInstance(self.parser.subs, tuple)

    def test_subs_accepts_iterable(self: Self, /) -> None:
        self.parser.subs = iter([self.run_sub])
        self.assertEqual(self.parser.subs, (self.run_sub,))

    def test_copy_preserves_configuration(self: Self, /) -> None:
        attr: str
        clone: SuperParser
        clone = self.parser.copy()
        self.assertIsNot(clone, self.parser)
        for attr in ("prog", "version", "description", "sub_name", "subs"):
            with self.subTest(attribute=attr):
                self.assertEqual(
                    getattr(clone, attr), getattr(self.parser, attr)
                )
        self.assertEqual(clone.help_flag.opts, self.parser.help_flag.opts)
        self.assertEqual(
            clone.version_flag.opts, self.parser.version_flag.opts
        )
        self.assertEqual(clone.parse_args(["r"]), ["run"])

    def test_copy_can_be_modified_independently(self: Self, /) -> None:
        clone: SuperParser
        clone = self.parser.copy()
        clone.description = "Different"
        clone.add_sub(name="new")
        clone.edit_help_flag(opts=("--assist",))
        clone.edit_version_flag(text="custom")
        self.assertEqual(self.parser.description, "Example command-line tool.")
        self.assertEqual(len(self.parser.subs), 2)
        self.assertEqual(self.parser.help_flag.opts, ("-h", "--help"))
        self.assertEqual(
            self.parser.version_flag.text, "%(prog)s, %(version)s"
        )

    def test_copy_constructor_overrides(self: Self, /) -> None:
        clone: SuperParser
        clone = SuperParser(self.parser, prog="other", version="9")
        self.assertEqual((clone.prog, clone.version), ("other", "9"))
        self.assertEqual(clone.subs, self.parser.subs)
        self.assertEqual(clone.description, self.parser.description)

    def test_not_implemented_leaves_settings_unchanged(self: Self, /) -> None:
        attr: str
        before: Any
        for attr in (
            "prog",
            "version",
            "description",
            "sub_name",
            "subs",
            "help_flag",
            "version_flag",
        ):
            with self.subTest(attribute=attr):
                before = getattr(self.parser, attr)
                setattr(self.parser, attr, NotImplemented)
                self.assertEqual(getattr(self.parser, attr), before)

    def test_canonical_subcommands(self: Self, /) -> None:
        name: str
        for name in ("run", "stop"):
            with self.subTest(name=name):
                self.assert_parse([name], [name])

    def test_aliases_are_normalized(self: Self, /) -> None:
        alias: str
        for alias in ("r", "execute"):
            with self.subTest(alias=alias):
                self.assert_parse([alias, "file.txt"], ["run", "file.txt"])

    def test_canonical_name_takes_precedence_over_alias(self: Self, /) -> None:
        self.parser.add_sub(name="r")
        self.assert_parse(["r"], ["r"])

    def test_first_matching_alias_wins(self: Self, /) -> None:
        self.parser.add_sub(name="other", aliases=("r",))
        self.assert_parse(["r"], ["run"])

    def test_subcommand_arguments_are_preserved(self: Self, /) -> None:
        args: list[str]
        args = ["run", "file.txt", "--unknown", "-h", "", "--"]
        self.assert_parse(args, args)

    def test_input_list_is_not_mutated(self: Self, /) -> None:
        args: list[str]
        args = ["r", "file.txt"]
        self.assert_parse(args, ["run", "file.txt"])
        self.assertEqual(args, ["r", "file.txt"])

    def test_iterable_arguments(self: Self, /) -> None:
        self.assertEqual(
            self.parser.parse_args(iter(["r", "x"])), ["run", "x"]
        )
        self.assertEqual(self.parser.parse_args(("stop",)), ["stop"])

    def test_sys_argv_when_args_is_none(self: Self, /) -> None:
        with patch.object(sys, "argv", ["demo", "r", "file.txt"]):
            self.assertEqual(self.parser.parse_args(), ["run", "file.txt"])
            self.assertEqual(self.parser.parse_args(None), ["run", "file.txt"])
            self.assert_parse_error([], "Flag or command required!")

    def test_missing_subcommand(self: Self, /) -> None:
        self.assert_parse_error([], "Flag or command required!")
        self.assert_parse_error(["--"], "Flag or command required!")

    def test_unknown_subcommand(self: Self, /) -> None:
        name: str
        for name in ("unknown", "RUN", ""):
            with self.subTest(name=name):
                self.assert_parse_error([name], f"Unknown command {name!r}!")

    def test_invalid_global_options(self: Self, /) -> None:
        args: list[str]
        for args in (["-x"], ["--unknown"], ["--help=value"], ["-hx"]):
            with self.subTest(args=args):
                self.assert_parse_error(args, "Error in getopt!")

    def test_end_of_options(self: Self, /) -> None:
        self.assert_parse(["--", "r", "-h"], ["run", "-h"])
        self.assert_parse_error(["--", "--help"], "Unknown command '--help'!")

    def test_help_flags(self: Self, /) -> None:
        expected: str
        flag: str
        expected = (
            "usage: demo [-h|--help|-V|--version] command ...\n\n"
            "Example command-line tool.\n\n"
            "flags:\n"
            "  -h, --help\n"
            "    Print this message and return.\n"
            "  -V, --version\n"
            "    Print the version and return.\n\n"
            "command\n"
            "  run (r, execute)\n"
            "    Run the tool.\n"
            "  stop\n"
            "    Stop the tool.\n"
        )
        for flag in ("-h", "--help"):
            with self.subTest(flag=flag):
                self.assert_parse([flag], [], expected)

    def test_version_flags(self: Self, /) -> None:
        flag: str
        for flag in ("-V", "--version"):
            with self.subTest(flag=flag):
                self.assert_parse([flag], [], "demo, 1.2.3\n")

    def test_global_flag_before_subcommand(self: Self, /) -> None:
        self.assert_parse(["--version", "run"], [], "demo, 1.2.3\n")

    def test_first_global_flag_wins(self: Self, /) -> None:
        args: list[str]
        help_text: str
        help_text = self.parser.help_flag.apply(self.parser) + "\n"
        for args in (["-h", "-V"], ["-hV"]):
            with self.subTest(args=args):
                self.assert_parse(args, [], help_text)
        for args in (["-V", "-h"], ["-Vh"]):
            with self.subTest(args=args):
                self.assert_parse(args, [], "demo, 1.2.3\n")

    def test_custom_help_flag(self: Self, /) -> None:
        flag: str
        self.parser.edit_help_flag(opts=("-?", "--assist"), help="Get help.")
        self.assertIn(
            "  -?, --assist\n    Get help.", self.parser.flags_help()
        )
        for flag in ("-?", "--assist"):
            with self.subTest(flag=flag):
                self.assert_parse(
                    [flag], [], self.parser.help_flag.apply(self.parser) + "\n"
                )
        self.assert_parse_error(["-h"], "Error in getopt!")

    def test_custom_version_flag(self: Self, /) -> None:
        flag: str
        self.parser.edit_version_flag(
            opts=("-v", "--release"),
            text="%(prog)s release %(version)s  ",
            help="Show release.",
        )
        for flag in ("-v", "--release"):
            with self.subTest(flag=flag):
                self.assert_parse([flag], [], "demo release 1.2.3\n")
        self.assertIn(
            "  -v, --release\n    Show release.", self.parser.flags_help()
        )
        self.assert_parse_error(["-V"], "Error in getopt!")

    def test_disabled_help_and_version_flags(self: Self, /) -> None:
        flag: str
        self.parser.edit_help_flag(opts=())
        self.parser.edit_version_flag(opts=())
        self.assertEqual(self.parser.flags_help(), "")
        self.assertEqual(self.parser.usage(), "usage: demo command ...")
        for flag in ("-h", "--help", "-V", "--version"):
            with self.subTest(flag=flag):
                self.assert_parse_error([flag], "Error in getopt!")
        self.assert_parse(["run"], ["run"])

    def test_usage(self: Self, /) -> None:
        self.assertEqual(
            self.parser.usage(),
            "usage: demo [-h|--help|-V|--version] command ...",
        )

    def test_usage_ignores_invalid_and_duplicate_options(
        self: Self, /
    ) -> None:
        self.parser.edit_help_flag(opts=("-h", "-h", "bad", "-abc", "--help"))
        self.parser.edit_version_flag(opts=("-h", "--version"))
        self.assertEqual(
            self.parser.usage(),
            "usage: demo [-h|--help|--version] command ...",
        )

    def test_flags_help(self: Self, /) -> None:
        self.assertEqual(
            self.parser.flags_help(),
            "flags:\n  -h, --help\n    Print this message and return.\n"
            "  -V, --version\n    Print the version and return.",
        )

    def test_subs_help(self: Self, /) -> None:
        self.assertEqual(
            self.parser.subs_help(),
            "command\n  run (r, execute)\n    Run the tool.\n"
            "  stop\n    Stop the tool.",
        )

    def test_multiline_help_and_description(self: Self, /) -> None:
        self.parser.description = "First line  \nSecond line\n"
        self.parser.subs = ()
        self.parser.add_sub(name="run", help="First line  \nSecond line\n")
        self.assertEqual(
            self.parser.subs_help(),
            "command\n  run\n    First line\n    Second line",
        )
        self.assertIn(
            "\n\nFirst line\nSecond line\n\n",
            self.parser.help_flag.apply(self.parser),
        )

    def test_help_without_description_or_subcommands(self: Self, /) -> None:
        parser: SuperParser
        parser = SuperParser(prog="demo", version="1")
        parser.edit_version_flag(opts=())
        self.assertEqual(
            parser.help_flag.apply(parser),
            "usage: demo [-h|--help] ...\n\n"
            "flags:\n  -h, --help\n    Print this message and return.",
        )

    def test_no_subcommands_registered(self: Self, /) -> None:
        self.parser.subs = ()
        self.assert_parse_error(["run"], "Unknown command 'run'!")
        self.assert_parse(["--version"], [], "demo, 1.2.3\n")


if __name__ == "__main__":
    unittest.main(verbosity=2)
