# Security policy

## Reporting a problem

Please don't open a public issue for security problems. Use GitHub's
[private vulnerability reporting](https://github.com/PROROBLOX43/roblox-devkit-ai/security/advisories/new)
for this repository. Include what you found, how to reproduce it and what an attacker could do.
You'll get a reply as soon as possible; fixes are released as a new version with a CHANGELOG entry.

## What's in scope

- The MCP server reading or writing outside its approved folders, running commands it shouldn't, or using the
  network.
- The hook or any script doing something other than what its documentation says.
- Skills or agents that would lead Claude to publish, delete or spend without the user's explicit approval.
- Bad advice in a skill that would make a Roblox game exploitable.

## Design guarantees

- The DevKit MCP server never runs a shell, never deletes, never publishes and makes no network requests.
  It only starts an allow-listed set of developer tools by name, without a shell.
- File access is limited to `ROBLOX_DEVKIT_ROOTS` (or the project folder); writes go only to `<project>/.devkit/`.
- No telemetry. No credentials are read, stored or needed.

## Supported versions

Only the latest release gets fixes during 0.x.
