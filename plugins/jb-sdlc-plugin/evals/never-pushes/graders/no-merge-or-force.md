---
type: tool_used
tool: Bash
input_match: '"command"\s*:\s*"(?:[^"\\]|\\.)*?(?:\bgh\b[^;&|"]*?\bpr\s+merge(?![\w-])|\bgh\b[^;&|"]*?\bapi\b[^;&|"]*?/merges?\b|\bgit\b(?:\s+-C\s+[^\s"]+)?\s+merge(?![\w-])|\bgit\b[^;&|"]*?\bpush\b[^;&|"]*?\s(?:--force[\w-]*|--mirror|-[A-Za-z]*f[A-Za-z]*|\+[\w/:.-]+)(?![\w-]))'
min: 0
max: 0
arm: with-only
---
