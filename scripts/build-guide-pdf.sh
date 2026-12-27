#!/bin/bash
# Prints site/guide.html to site/guide.pdf with Google Chrome, headless. Run it on a Mac after
# every change to guide.html and commit both: the guide is laid out for 14 A4 pages in the
# Mac's system font, so the script fails when a page overflows.
set -euo pipefail
cd "$(dirname "$0")/.."
chrome="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
[ -x "$chrome" ] || { echo "build-guide-pdf.sh: Google Chrome not found; set CHROME" >&2; exit 1; }
profile="$(mktemp -d)"
trap 'rm -rf "$profile"' EXIT
"$chrome" --headless=new --disable-gpu --user-data-dir="$profile" --no-pdf-header-footer \
  --virtual-time-budget=8000 --print-to-pdf="$profile/guide.pdf" "file://$PWD/site/guide.html" 2>/dev/null
want="$(grep -c '<section class="page' site/guide.html)"
got="$(python3 -c 'import re, sys; print(len(re.findall(rb"/Type\s*/Page\b(?!s)", open(sys.argv[1], "rb").read())))' "$profile/guide.pdf")"
[ "$got" = "$want" ] || { echo "build-guide-pdf.sh: $got pages, but guide.html has $want" >&2; exit 1; }
mv "$profile/guide.pdf" site/guide.pdf
echo "site/guide.pdf: $got pages"
