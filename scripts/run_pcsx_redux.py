#!/usr/bin/env python3
"""Launch PCSX-Redux for an R4 trace attempt when full automation is available."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def first_existing(patterns: tuple[str, ...], base: Path) -> Path | None:
    for pattern in patterns:
        matches = sorted(base.glob(pattern))
        if matches:
            return matches[0]
    return None


def parse_args() -> argparse.Namespace:
    default_rom = first_existing(("*.cue", "*.iso", "*.bin"), ROOT / "roms")
    default_bios = first_existing(("*.BIN", "*.bin"), ROOT / "bios")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcsx-bin", default=os.environ.get("PCSX_REDUX_BIN"))
    parser.add_argument("--rom", default=str(default_rom.relative_to(ROOT)) if default_rom else None)
    parser.add_argument("--bios", default=str(default_bios.relative_to(ROOT)) if default_bios else None)
    parser.add_argument("--lua", default="lua/r4_trace.lua")
    parser.add_argument("--log", default="traces/current/pcsx-redux.log")
    parser.add_argument("--run", action="store_true", help="Start emulation immediately.")
    parser.add_argument("--testmode", action="store_true", help="Ask PCSX-Redux to exit in test mode.")
    parser.add_argument("--dry-run", action="store_true", help="Print the command without launching.")
    parser.add_argument("--extra-arg", action="append", default=[])
    return parser.parse_args()


def resolve(path_text: str | None) -> Path | None:
    if not path_text:
        return None
    path = Path(path_text)
    if path.is_absolute():
        return path
    return ROOT / path


def main() -> int:
    args = parse_args()
    if not args.pcsx_bin:
        print(
            "PCSX_REDUX_BIN is not set. Semi-automatic mode is ready; "
            "set PCSX_REDUX_BIN or pass --pcsx-bin for full launch mode.",
            file=sys.stderr,
        )
        return 2

    rom = resolve(args.rom)
    bios = resolve(args.bios)
    lua = resolve(args.lua)
    log = resolve(args.log)

    if rom is None or not rom.exists():
        print(f"ROM path is missing or not found: {rom}", file=sys.stderr)
        return 1
    if bios is None or not bios.exists():
        print(f"BIOS path is missing or not found: {bios}", file=sys.stderr)
        return 1
    if lua is None or not lua.exists():
        print(f"Lua trace file is missing or not found: {lua}", file=sys.stderr)
        return 1

    log.parent.mkdir(parents=True, exist_ok=True)
    command = [
        args.pcsx_bin,
        "-bios",
        str(bios),
        "-iso",
        str(rom),
        "-dofile",
        str(lua),
        "-stdout",
        "-lua_stdout",
        "-logfile",
        str(log),
    ]
    if args.run:
        command.append("-run")
    if args.testmode:
        command.append("-testmode")
    command.extend(args.extra_arg)

    print(" ".join(command))
    if args.dry_run:
        return 0
    return subprocess.run(command, cwd=ROOT, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
