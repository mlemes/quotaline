#!/usr/bin/env python3
"""Verify the installed Quotaline command in the CI network-disabled container."""

import json
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

CASES = (
    (
        "zero-reset-omitted-plus-41-week-fixed-reset",
        b'{"rate_limits":{"five_hour":{"used_percentage":0},'
        b'"seven_day":{"used_percentage":41,"resets_at":1738425600}}}',
        "Claude         session   0% · resets --        "
        "| week  41% · resets Sat 16:00\n".encode(),
    ),
    (
        "out-of-range-session-reset-keeps-week",
        b'{"rate_limits":{"five_hour":{"used_percentage":37,"resets_at":1e18},'
        b'"seven_day":{"used_percentage":41,"resets_at":1738425600}}}',
        "Claude         session   --                    "
        "| week  41% · resets Sat 16:00\n".encode(),
    ),
)


def verify() -> bytes:
    repo = Path(__file__).resolve().parent.parent
    with tempfile.TemporaryDirectory(prefix="installed-statusline-smoke-") as temporary:
        root = Path(temporary).resolve()
        if root.is_relative_to(repo):
            raise ValueError("temporary directory must be outside the checkout")
        home = root / "home"
        work = root / "work"
        dest = root / "installed"
        home.mkdir()
        work.mkdir()
        env = {
            "HOME": str(home),
            "PATH": "/usr/local/bin:/usr/bin:/bin",
            "TZ": "UTC",
            "LC_ALL": "C",
            "PYTHONUTF8": "1",
        }
        bash = ["bash", "--noprofile", "--norc"]
        installed = subprocess.run(
            [*bash, str(repo / "install.sh"), "--no-agy", "--dest", str(dest)],
            cwd=work,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=30,
        )
        if installed.returncode:
            raise ValueError(
                f"install.sh exited {installed.returncode}, "
                f"stdout={installed.stdout!r}, stderr={installed.stderr!r}"
            )

        settings = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
        command = settings["statusLine"]["command"]
        source = dest / "src"
        expected_command = [f"PYTHONPATH={source}", "python3", "-m", "usage_statusline"]
        if not isinstance(command, str) or shlex.split(command) != expected_command:
            raise ValueError(f"statusLine.command does not invoke the installed CLI: {command!r}")
        package = source / "usage_statusline"
        entry_point = package / "__main__.py"
        if (
            not entry_point.is_file()
            or package.resolve() != package
            or entry_point.resolve() != entry_point
        ):
            raise ValueError(f"installed destination has no copied CLI at {entry_point}")

        verified = []
        for name, stdin, expected_stdout in CASES:
            try:
                rendered = subprocess.run(
                    [*bash, "-c", command],
                    cwd=work,
                    env=env,
                    input=stdin,
                    capture_output=True,
                    timeout=30,
                )
            except (subprocess.TimeoutExpired, OSError) as error:
                raise ValueError(
                    f"case {name!r}: renderer {type(error).__name__}: {error}"
                ) from error
            if rendered.returncode or rendered.stderr or rendered.stdout != expected_stdout:
                raise ValueError(
                    f"case {name!r}: renderer exited {rendered.returncode}, "
                    f"stderr={rendered.stderr!r}, "
                    f"stdout expected {expected_stdout!r}, got {rendered.stdout!r}"
                )
            verified.append(rendered.stdout)
        return b"".join(verified)


if __name__ == "__main__":
    try:
        sys.stdout.buffer.write(verify())
    except (KeyError, OSError, TypeError, ValueError, subprocess.SubprocessError) as error:
        print(f"installed statusline smoke failed: {error}", file=sys.stderr)
        sys.exit(1)
