"""Compile and run the RUSH source-level checks without starting Unreal."""

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROUTES = ("Beijing", "Coast", "Pass", "Shenyang")
TESTS = ("m4test", "nitrocheck", "reapplycheck", "course05check", "training07check", "session09check", "drive11check", "zgccheck")


def extract_track(source, build):
    """Use the runtime's curve, elevation, heading and position calculations."""
    header = (source / "RushTrack.h").read_text(encoding="utf-8-sig")
    code = (source / "RushTrack.cpp").read_text(encoding="utf-8-sig")
    hud = (source / "RushHUD.cpp").read_text(encoding="utf-8-sig")
    try:
        declaration = header[header.index("class AActor;"):]
        methods = code[code.index("FRushTrack::FRushTrack()"):code.index("namespace RushScenery")]
    except ValueError as exc:
        raise ValueError("Check the track declarations and scenery boundary in run.py") from exc

    # Make each curve table accessible for independent geometric checks.
    parts = ['#include "RushCourseCatalog.h"', '#include "RushZgcRouteData.h"', declaration, methods]
    for route in ROUTES:
        table = re.search(
            rf"static constexpr double {route}\[\]\[4\]\s*=\s*\{{.*?\}};",
            methods, re.DOTALL,
        )
        hud_name = "Mountain" if route == "Pass" else route
        sites = re.search(
            rf"static constexpr FSite {hud_name}\[\]\s*=\s*\{{(.*?)\}};",
            hud, re.DOTALL,
        )
        if not table or not sites:
            raise ValueError(f"Missing bend or landmark data for {route}")
        parts.append(table.group())
        positions = re.findall(r"\{\s*([\d.]+)\s*,\s*TEXT\(", sites.group(1))
        if not positions or len(positions) != sites.group(1).count("TEXT("):
            raise ValueError(f"Could not read all landmark positions for {route}")
        parts.append(f"static constexpr double {route}Sites[]={{" + ",".join(positions) + "};")
    (build / "course05check.generated.h").write_text("\n".join(parts), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parent, help="folder containing Source/Rush")
    parser.add_argument("--test", choices=TESTS, help="run a single check instead of the full suite")
    args = parser.parse_args()
    tests = (args.test,) if args.test else TESTS
    source = args.root.resolve() / "Source" / "Rush"
    compiler = os.environ.get("CXX") or ("cl.exe" if os.name == "nt" else "clang++")
    tool = shutil.which(compiler)
    if not tool:
        raise RuntimeError(f"Cannot find {compiler}. See Tests/README.md for compiler setup.")
    msvc = Path(tool).name.lower() in {"cl", "cl.exe", "clang-cl", "clang-cl.exe"}
    with tempfile.TemporaryDirectory(prefix=".checks-", dir=HERE) as tmp:
        build = Path(tmp)
        if "course05check" in tests or "training07check" in tests or "session09check" in tests or "drive11check" in tests or "zgccheck" in tests:
            extract_track(source, build)
        for test in tests:
            print(f"\n--- {test} ---", flush=True)
            binary = test + (".exe" if os.name == "nt" else "")
            if msvc:
                flags = ["/nologo", "/std:c++20", "/EHsc", "/utf-8", "/W3", "/O2",
                         "/UNDEBUG", f"/I{source}", f"/I{build}", f"/Fe:{binary}"]
            else:
                flags = ["-std=c++20", "-Wall", "-Wextra", "-O2", "-UNDEBUG",
                         "-I", str(source), "-I", tmp, "-o", binary]
            subprocess.run([tool, *flags, str(HERE / f"{test}.cpp")], cwd=build, check=True)
            subprocess.run([str(build / binary)], cwd=build, check=True)
    print("\nAll RUSH checks passed.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as error:
        print(f"RUSH checks failed: {error}", file=sys.stderr)
        sys.exit(1)
