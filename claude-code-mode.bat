@echo off
REM Starts Claude Code in lean legal-desk mode on Windows (ignores global user plugins/skills/MCPs/CLAUDE.md).
cd /d "%~dp0" || exit /b 1
set CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1
claude --setting-sources project,local --strict-mcp-config --no-chrome %*
