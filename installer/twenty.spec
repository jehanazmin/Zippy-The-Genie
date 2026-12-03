import os
import sys

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
WEB = os.path.join(ROOT, "build", "web")
ICON = os.path.join(ROOT, "installer", "assets", "icon.ico" if sys.platform == "win32" else "icon.png")

if not os.path.isfile(os.path.join(WEB, "index.html")):
    raise SystemExit("build/web is missing. Run installer/build.py, which builds the page first.")

datas = [
    (WEB, "web"),
    (os.path.join(ROOT, "twenty", "schema_sqlite.sql"), "twenty"),
    (os.path.join(ROOT, "twenty", "schema_postgres.sql"), "twenty"),
]
hiddenimports = [
    "twenty.api",
    "uvicorn.logging",
    "uvicorn.loops.auto",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.lifespan.on",
    "tiktoken_ext",
    "tiktoken_ext.openai_public",
]
for package in ("langgraph", "langchain_core", "langchain_openai", "openai", "tiktoken"):
    try:
        hiddenimports += collect_submodules(package, filter=lambda name: ".postgres" not in name and ".tests" not in name)
        datas += collect_data_files(package)
    except Exception as error:
        print(f"warning: could not collect {package}: {error}")

a = Analysis(
    [os.path.join(ROOT, "installer", "run_game.py")],
    pathex=[ROOT],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["psycopg", "psycopg_pool", "pytest", "langgraph.checkpoint.postgres"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="TwentyQuestions",
    console=False,
    icon=ICON,
)
coll = COLLECT(exe, a.binaries, a.datas, name="TwentyQuestions")
