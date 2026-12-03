---
name: data-persistence
description: Save and load Roblox player data safely - DataStores with session locking, retries, autosave and shutdown saves, schema versions and migrations, Robux purchase receipts, ordered data stores for leaderboards, and dupe/rollback prevention. Use for any saving, loading, currency persistence or ProcessReceipt work.
license: MIT
---

# Data persistence

Data loss and duplication bugs end games. Use a proven pattern; don't improvise.

## Choose the approach

- Existing library in the project (ProfileStore, ProfileService, SafeStore, DataStore2)? **Keep it** and use it correctly.
- New project: a session-locked wrapper such as SafeStore (github.com/PROROBLOX43/safe-store) or ProfileStore. Writing your own? Follow every rule below.

## Rules

1. **Session lock**: a player's data is open on one server at a time (lock written with `UpdateAsync`, refreshed on autosave, released on leave). Stops "join a second server" dupes.
2. **UpdateAsync, not SetAsync**, for player data; never blind-overwrite after a failed load.
3. **pcall + retry with backoff** on every call; respect request budgets (`DataStoreService:GetRequestBudgetForRequestType`).
4. **Failed load = don't play with default data.** Kick with a friendly message or keep retrying; saving defaults over real data is how rollbacks happen.
5. **Autosave** every 1–5 minutes, **save on PlayerRemoving**, **save everyone in `game:BindToClose`** (parallel, within the shutdown window).
6. **Schema version** in the data; migrate old versions on load; reconcile new template keys without overwriting.
7. Keep data JSON-friendly: no Instances, no NaN/inf, no mixed array/dictionary tables; stay well under the 4 MB per-key limit.
8. Server-only. Clients get a read-only view (attributes or a replication remote).

## Purchases (ProcessReceipt)

- Developer products are granted **only** in `MarketplaceService.ProcessReceipt`.
- Idempotent: store handled `PurchaseId`s in the player's data; skip duplicates.
- Grant, **save**, then return `PurchaseGranted`. If the player left, loading failed or saving failed: return `NotProcessedYet` so Roblox retries.
- Game passes: check `UserOwnsGamePassAsync` on join; after `PromptGamePassPurchaseFinished` re-check ownership before granting.

## Leaderboards

OrderedDataStore with integer values, written at most every few minutes per player; read top N with `GetSortedAsync` and cache it (refresh ~60 s).

## Test

- Studio: enable *Studio Access to API Services* on a test place (never test against production data stores casually; use a separate store name like `PlayerData_dev`).
- Scenarios: join → change data → leave → rejoin; two servers (lock); shutdown during play; simulated failure (wrap calls to fail) → no data loss.
- `remote_security_audit` flags unsafe ProcessReceipt and GetAsync/SetAsync races.
