#!/usr/bin/env bash
# Prints the address of the web app as the browser sees it: the forwarded
# https://<codespace>-3000.app.github.dev address in a codespace, else http://localhost:3000.
name="${CODESPACE_NAME:-}"
domain="${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-}"
# Some shells started by the editor do not get the codespace variables; Codespaces also writes
# them to this file.
vars=/workspaces/.codespaces/shared/environment-variables.json
if [ -z "$name" ] && [ -r "$vars" ]; then
  name=$(sed -n 's/.*"CODESPACE_NAME" *: *"\([^"]*\)".*/\1/p' "$vars" | head -n 1)
  domain=$(sed -n 's/.*"GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN" *: *"\([^"]*\)".*/\1/p' "$vars" | head -n 1)
fi
if [ -n "$name" ]; then
  echo "https://${name}-3000.${domain:-app.github.dev}"
else
  echo "http://localhost:3000"
fi
