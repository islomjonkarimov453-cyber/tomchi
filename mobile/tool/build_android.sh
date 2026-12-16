#!/usr/bin/env bash
set -euo pipefail

# Tomchi — Android release APK yig'ish (macOS / Linux).
# Ishga tushirish: ./tool/build_android.sh
# Boshqa server: API_BASE_URL=https://... ./tool/build_android.sh

cd "$(dirname "$0")/.."

API_BASE_URL="${API_BASE_URL:-https://tomchi.pythonanywhere.com/api}"

echo "API manzili: $API_BASE_URL"
flutter pub get
flutter build apk --release --dart-define="API_BASE_URL=$API_BASE_URL"

echo ""
echo "TAYYOR: $(pwd)/build/app/outputs/flutter-apk/app-release.apk"
