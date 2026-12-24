#!/bin/zsh
# Starts Claude Code in lean legal-desk mode (ignores global user plugins/skills/MCPs/CLAUDE.md).
# Double-click in Finder or run ./claude-code-mode.command [args]
cd "${0:A:h}" || exit 1
CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1 exec "$HOME/.local/bin/claude" \
  --setting-sources project,local \
  --strict-mcp-config \
  --no-chrome \
  "$@"
