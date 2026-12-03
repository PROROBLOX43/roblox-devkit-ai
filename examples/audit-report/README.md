# Example audit report

[`REPORT.md`](REPORT.md) is the real, unedited output of the DevKit checks on
[`mcp/tests/fixtures/vulnerable-game`](../../mcp/tests/fixtures/vulnerable-game), a small Rojo project written
on purpose with the mistakes that most often get Roblox games exploited or broken: client-sent prices,
an admin remote anyone can fire, a remote `require()`, `loadstring`, a ProcessReceipt that never retries,
GetAsync/SetAsync without a session lock, and a `while true` loop with no yield.
[`report.json`](report.json) holds the raw tool results.

Regenerate it (no Claude needed):

```
python scripts/devkit_report.py mcp/tests/fixtures/vulnerable-game \
  --out examples/audit-report/REPORT.md --json examples/audit-report/report.json \
  --title "DevKit audit: vulnerable-game (test fixture)"
```

The script exits with code 1 when the verdict is NOT READY, so you can use it as a CI gate for your own game.
Inside Claude Code, ask for an audit and the `security-auditor` and `performance-engineer` agents call the
same checks through the MCP server, then read the flagged code before reporting.
