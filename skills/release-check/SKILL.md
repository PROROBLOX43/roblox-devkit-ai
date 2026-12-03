---
name: release-check
description: Pre-release validation for a Roblox game or update - automated gate (release_validate), security and performance sign-off, multi-device playtest, data and purchase safety, content maturity and policy checks, store page and rollback plan. Use before publishing a game, update, template or asset pack. Never publishes without explicit user approval.
license: MIT
---

# Release check

## 1. Automated gate

`release_validate` on the project (and `asset_export_validate` on any shipped models). Every **error** blocks the release. Warnings need a decision ("accepted because ...").

## 2. Manual checklist

**Gameplay**: core loop playtested start to finish (`playtest` skill), including new player, returning player, and late game. Console clean on server and client.

**Devices**: phone landscape, tablet, PC, gamepad; UI readable and nothing off-screen; performance acceptable in phone emulation / Performance Simulator (numbers recorded).

**Data**: join → play → leave → rejoin keeps progress; shutdown save works; schema version bumped with a migration if data changed; dev/test data stores not used in production.

**Monetization**: each product/pass bought in a test (Studio test purchases); ProcessReceipt idempotent; prices and odds shown (paid random items); PolicyService checks in place.

**Security**: `remote_security_audit` reviewed; no `require(<asset id>)`, `loadstring`, unknown free-model scripts, or debug/admin backdoors left in.

**Content and policy**: content maturity questionnaire answers still accurate; no copyrighted assets/music without rights; text filtered (TextService) wherever players type.

**Store page**: title, description, icon and thumbnails current; update notes ready.

**Rollback**: previous version noted (Roblox keeps place version history); `project_snapshot` taken for file-based projects; know how to restore.

## 3. Report and ask

Present: verdict, blocking issues, accepted warnings, what was verified on which devices, and what wasn't. **Ask the user to publish**; don't publish or update a live game yourself unless they explicitly tell you to, and never touch production data stores as part of a check.
