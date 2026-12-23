#!/bin/bash
# Save an API key in the Mac's password store (Keychain). Run this in the Terminal app.
#   agents/save-key.sh nebius
# The key is hidden as you paste it and is never written to a file or shown.
# (Apple's own hidden prompt cuts keys at 128 characters, so this reads the key itself.)
set -euo pipefail
name="${1:-}"
[[ "$name" =~ ^[a-z0-9-]+$ ]] || { sed -n '2,4p' "$0"; exit 1; }
read -r -s -p "Paste the $name key, then press Return (it stays hidden): " key; echo
key="$(printf %s "$key" | tr -d '[:space:]')"
[[ "$key" =~ ^[A-Za-z0-9._=+/-]{20,}$ ]] || { echo "That does not look like a key. Nothing was saved."; exit 1; }
# Sent through a pipe, so the key never shows up in the list of running programs.
printf 'add-generic-password -U -a "%s" -s "skybench-%s" -w "%s"\n' "$USER" "$name" "$key" | security -i >/dev/null
saved="$(security find-generic-password -a "$USER" -s "skybench-$name" -w)"
[[ "$saved" == "$key" ]] || { echo "The saved key does not match what you pasted. Try again."; exit 1; }
echo "Saved: ${#key} characters."
