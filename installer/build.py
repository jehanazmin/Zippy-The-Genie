import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
BUILD = ROOT / "build"
DIST = ROOT / "dist"
APP = DIST / "TwentyQuestions"
KEY_PATTERN = re.compile(rb"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{20,}")
FORBIDDEN_NAMES = {".env", "settings.json", "twenty.db"}

def run(command, cwd=ROOT):
    print(">", " ".join(str(part) for part in command), flush=True)
    subprocess.run([str(part) for part in command], cwd=cwd, check=True)

def tool(name):
    found = shutil.which(name)
    if not found:
        raise SystemExit(f"{name} was not found. Install it first (see DEVELOPING.md).")
    return found

def build_web():
    npm = tool("npm")
    run([npm, "ci" if (FRONTEND / "package-lock.json").exists() else "install"], cwd=FRONTEND)
    run([tool("npx"), "nuxt", "generate"], cwd=FRONTEND)
    target = BUILD / "web"
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(FRONTEND / ".output" / "public", target)

def build_app():
    shutil.rmtree(APP, ignore_errors=True)
    run([sys.executable, "-m", "PyInstaller", ROOT / "installer" / "twenty.spec", "--noconfirm", "--clean",
         "--distpath", DIST, "--workpath", BUILD / "pyinstaller"])

def check_clean(folder: Path):
    problems = []
    for path in folder.rglob("*"):
        if path.name in FORBIDDEN_NAMES or path.name.endswith(".db"):
            problems.append(f"forbidden file: {path}")
        elif path.is_file() and path.stat().st_size < 200_000_000 and KEY_PATTERN.search(path.read_bytes()):
            problems.append(f"looks like an API key inside: {path}")
    if problems:
        raise SystemExit("Refusing to package:\n" + "\n".join(problems))
    print(f"Checked {folder}: no .env, no database, no API key.")

def iscc():
    found = shutil.which("iscc")
    if found:
        return found
    for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles")):
        if base and (Path(base) / "Inno Setup 6" / "ISCC.exe").exists():
            return str(Path(base) / "Inno Setup 6" / "ISCC.exe")
    raise SystemExit("Inno Setup 6 (ISCC.exe) was not found. Install it from jrsoftware.org.")

def package(version: str):
    if sys.platform == "win32":
        run([iscc(), f"/DMyAppVersion={version}", ROOT / "installer" / "windows" / "TwentyQuestions.iss"])
    elif sys.platform.startswith("linux"):
        run(["bash", ROOT / "installer" / "linux" / "build_linux.sh", version])
    else:
        print(f"No installer format for {sys.platform}; the app folder is in {APP}")

def main():
    parser = argparse.ArgumentParser(description="Build the Twenty Questions player installer for this computer's system.")
    parser.add_argument("--version", default="0.0.0")
    parser.add_argument("--skip-web", action="store_true", help="reuse build/web from an earlier run")
    parser.add_argument("--skip-package", action="store_true", help="stop after the app folder in dist/")
    options = parser.parse_args()
    version = options.version.lstrip("v")
    if not options.skip_web:
        build_web()
    build_app()
    check_clean(APP)
    if not options.skip_package:
        package(version)
    print("Done. Look in", DIST)

if __name__ == "__main__":
    main()
