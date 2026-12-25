#!/bin/bash
# Opens the test page in Chromium. --test-type hides the bar about --no-sandbox, which a container needs.
exec chromium --no-sandbox --test-type --no-first-run --no-default-browser-check --disable-sync \
  --disable-background-networking --disable-component-update --password-store=basic --disable-dev-shm-usage \
  --user-data-dir=/tmp/profile --lang=en-US --start-maximized "$1" >/tmp/chromium.log 2>&1
