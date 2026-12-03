# System designs (short, proven shapes)

Each entry: who owns state, the remote contract, and the traps. Pair with the specialist skill where noted.

**Player data** (`data-persistence`): server loads on join with a session lock, edits in memory, autosaves, saves on leave and BindToClose. Schema has `version`. Clients get a read-only copy via attributes or a replication remote.

**Currency**: server-only integers. All changes go through one `EconomyService.add(player, amount, reason)` that clamps, logs the reason, and marks data dirty. Never accept amounts from the client.

**Inventory**: server table of item ids (+ counts/instance data). Client requests `Equip(itemId)`; server checks ownership, then equips. Unique items get server-generated ids so trades can't duplicate them.

**Shop / purchases**: prices live in server config. Client sends `Buy(itemId)`; server checks price, balance, ownership, cooldown, then deducts and grants in one step. Robux: developer products only in `ProcessReceipt` (idempotent by PurchaseId, save before `PurchaseGranted`); passes via `UserOwnsGamePassAsync` on join and `PromptGamePassPurchaseFinished` re-check.

**Combat** (`combat-systems`): client predicts visuals; server validates every hit (cooldown, range, line of sight, target alive) and applies damage. Weapon stats are server config.

**Matchmaking / rounds**: a server state machine (Intermission → Starting → InRound → Results) driven by one loop; clients receive state changes, never drive them. Cross-server queues use MemoryStoreService (sorted maps/queues) and TeleportService with reserved servers.

**Quests**: data-driven definitions in config (`id, objective type, target, reward`); server tracks progress from game events (not client claims); rewards granted once (store completed ids).

**Trading**: server-owned trade sessions; both sides confirm the *final* offer after a short lock delay; server re-validates ownership at commit and swaps atomically in memory, then saves both (or uses a two-phase record) so a crash can't dupe.

**Daily rewards / streaks**: server time only (`os.time()`), store last-claim day index; one claim per UTC day; streak resets on a missed day.

**Settings**: per-player saved table (volume, graphics hints, keybinds); client applies them; server only stores validated values.

**Localization**: LocalizationTable + auto-translate for UI text; no string concatenation for sentences; leave room for longer strings in UI.

**Analytics**: AnalyticsService for economy/funnel/progression events at key moments (not every frame). Decide the events up front.

**Cross-server**: MessagingService for announcements and light signals (size/rate limits apply), MemoryStoreService for shared fast state, DataStores for persistence.

**Admin**: allow-list by UserId (or group rank) on the server; every admin remote re-checks permission; log actions. No hidden or remote-loaded admin scripts.

**Tutorial / onboarding**: first-session flag in player data; short, skippable steps triggered by real actions; measure drop-off with analytics funnels.
