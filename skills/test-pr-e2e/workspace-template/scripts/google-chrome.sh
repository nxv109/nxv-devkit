#!/bin/sh
# Google Chrome for the recorded evidence window (screen mode, macOS).
# With E2E_CHROME_LANGUAGE (e2e.chrome_language, e.g. ja) Chrome's UI uses that language: Chrome offers to
# translate pages that are not in its UI language, and that bubble would cover the page in the video. On macOS
# the UI language comes from AppleLanguages, which Playwright cannot pass itself (it rejects arguments that do
# not start with "-"). Playwright starts this file as the browser and every argument is forwarded unchanged.
chrome="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
if [ -n "${E2E_CHROME_LANGUAGE:-}" ]; then
  exec "$chrome" -AppleLanguages "(${E2E_CHROME_LANGUAGE})" "$@"
fi
exec "$chrome" "$@"
