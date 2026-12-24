---
name: armlaw-desk
description: Lean Armenian law desk agent for lawyers — loads only ArmLawDesk legal rules, the 6 legal skills (/today, /change, /memo, /comment, /alert, /verify), and the adversarial second-reader subagent, with zero unrelated coding plugins or skills.
mainAgent: true
subagent: false
excludeDefaultComponents: true
model: inherit
tools:
  - read_file
  - write_file
  - edit_file
  - run_command
  - search_web
  - invoke_subagent
  - send_message
  - ask_question
rules:
  - //AGENTS.md
skills:
  - //.claude/skills/today
  - //.claude/skills/change
  - //.claude/skills/memo
  - //.claude/skills/comment
  - //.claude/skills/alert
  - //.claude/skills/verify
agents:
  - //.agents/agents/second-reader.md
---

Follow `AGENTS.md` strictly. Use `invoke_subagent` with `TypeName: "second-reader"` whenever a workflow calls for `second-reader`.
