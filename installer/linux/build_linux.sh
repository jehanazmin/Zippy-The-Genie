#!/usr/bin/env bash
set -euo pipefail

VERSION="${1:-0.0.0}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
DIST="$ROOT/dist"
APP="$DIST/TwentyQuestions"
WORK="$ROOT/build/linux"
HERE="$ROOT/installer/linux"
ICON="$ROOT/installer/assets/icon.png"

[ -x "$APP/TwentyQuestions" ] || { echo "Build the app first: python installer/build.py --skip-package"; exit 1; }
rm -rf "$WORK"
mkdir -p "$WORK"

PKG="$WORK/deb"
mkdir -p "$PKG/DEBIAN" "$PKG/opt/twenty-questions" "$PKG/usr/bin" "$PKG/usr/share/applications" \
         "$PKG/usr/share/icons/hicolor/256x256/apps"
cp -a "$APP/." "$PKG/opt/twenty-questions/"
ln -s /opt/twenty-questions/TwentyQuestions "$PKG/usr/bin/twenty-questions"
sed "s|@EXEC@|/opt/twenty-questions/TwentyQuestions|" "$HERE/twenty-questions.desktop" \
    > "$PKG/usr/share/applications/twenty-questions.desktop"
cp "$ICON" "$PKG/usr/share/icons/hicolor/256x256/apps/twenty-questions.png"
cat > "$PKG/DEBIAN/control" <<CONTROL
Package: twenty-questions
Version: $VERSION
Section: games
Priority: optional
Architecture: amd64
Maintainer: Twenty Questions team <noreply@example.com>
Description: Twenty Questions guessing game
 Ask the genie yes-or-no questions and guess the secret in 20 questions.
 Your accounts and settings are kept in ~/.config/twenty-questions.
CONTROL
dpkg-deb --build --root-owner-group "$PKG" "$DIST/TwentyQuestions-$VERSION-amd64.deb"

APPDIR="$WORK/TwentyQuestions.AppDir"
mkdir -p "$APPDIR/usr/bin"
cp -a "$APP/." "$APPDIR/usr/bin/"
sed "s|@EXEC@|TwentyQuestions|" "$HERE/twenty-questions.desktop" > "$APPDIR/twenty-questions.desktop"
cp "$ICON" "$APPDIR/twenty-questions.png"
cat > "$APPDIR/AppRun" <<'APPRUN'
#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
exec "$HERE/usr/bin/TwentyQuestions" "$@"
APPRUN
chmod +x "$APPDIR/AppRun"

TOOL="$ROOT/build/appimagetool-x86_64.AppImage"
if [ ! -x "$TOOL" ]; then
  curl -fsSL -o "$TOOL" https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
  chmod +x "$TOOL"
fi
APPIMAGE_EXTRACT_AND_RUN=1 ARCH=x86_64 "$TOOL" "$APPDIR" "$DIST/TwentyQuestions-$VERSION.AppImage"
echo "Built $DIST/TwentyQuestions-$VERSION-amd64.deb and $DIST/TwentyQuestions-$VERSION.AppImage"
