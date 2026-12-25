#!/bin/bash
# No developer tools and no scripts typed into the address bar: an agent has to use the page as a person would.
mkdir -p /etc/chromium/policies/managed
echo '{"DeveloperToolsAvailability": 2, "URLBlocklist": ["javascript://*", "view-source:*"]}' > /etc/chromium/policies/managed/skybench.json
# Starts a private Linux desktop with nothing on it, then runs the given command there.
export DISPLAY=:1 XDG_SESSION_TYPE=x11 HOME=/tmp/home LANG=C.UTF-8
mkdir -p "$HOME"; touch "$HOME/.Xauthority"
Xvfb :1 -screen 0 1440x900x24 -nolisten tcp >/tmp/xvfb.log 2>&1 &
for i in $(seq 50); do xdpyinfo >/dev/null 2>&1 && break; sleep 0.1; done
xsetroot -solid grey50
openbox --config-file /bench/cloud/openbox.xml >/tmp/openbox.log 2>&1 &
sleep 0.5
exec dbus-run-session -- "$@"   # the message service every normal Linux desktop has
