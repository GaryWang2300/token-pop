#!/bin/zsh
# Builds "Token Pop.app" into build/. Run install.sh to put it in Applications.
set -e
cd "${0:A:h}"; rm -rf "build/Token Pop.app"; A="build/Token Pop.app/Contents"; mkdir -p "$A/MacOS" "$A/Resources"
swiftc -O -swift-version 5 -parse-as-library *.swift -o "$A/MacOS/TokenPop"
cp limits.py "$A/Resources/limits.py"; cp font/DepartureMono-1.500.otf font/LICENSE "$A/Resources/"
cat > "$A/Info.plist" <<'P'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>local.token-pop</string>
<key>CFBundleName</key><string>Token Pop</string>
<key>CFBundleExecutable</key><string>TokenPop</string>
<key>ATSApplicationFontsPath</key><string>.</string>
<key>CFBundleIconFile</key><string>icon</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>1.0</string>
<key>CFBundleVersion</key><string>1</string>
<key>LSMinimumSystemVersion</key><string>15.0</string>
<key>LSUIElement</key><true/>
</dict></plist>
P
I=build/icon.iconset; mkdir -p $I; "$A/MacOS/TokenPop" --icon build/icon.png
for n in 16 32 128 256 512; do sips -z $n $n build/icon.png --out $I/icon_${n}x${n}.png >/dev/null; sips -z $((n*2)) $((n*2)) build/icon.png --out $I/icon_${n}x${n}@2x.png >/dev/null; done
iconutil -c icns $I -o "$A/Resources/icon.icns"
codesign --force --sign - "build/Token Pop.app"
