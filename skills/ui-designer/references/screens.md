# Screen recipes

| Screen | Must have | Watch out for |
|---|---|---|
| Main menu | Play (primary), settings, shop; game identity art | Long intros; blocking players who just want to play |
| HUD | Health/currency/objective at corners; nothing in the centre third | Covering thumbsticks/jump on mobile; top-bar overlap |
| Inventory | Grid of items with rarity cue, equip/unequip, item details panel | Scrolling performance: reuse item templates; huge item counts |
| Shop | Item, price, what you get, owned state, confirm for expensive buys | Hidden prices; misleading "sale" timers; buttons that buy on first tap without confirm for large purchases |
| Leaderboard | Rank, name, score; player's own row pinned | Fetching ordered data stores too often (cache, refresh every ~60 s) |
| Settings | Audio sliders, graphics hints, controls, accessibility; saved per player | Settings that don't persist; unclear defaults |
| Quests | Objective, progress bar, reward, claim | Claim handled on the client (must be server) |
| Matchmaking | Mode select, queue status/time, cancel | Stuck states when teleport fails: show retry |
| Battle pass | Free/premium tracks, current tier, next reward | Unclear what's paid; must show prices before purchase |
| Trading | Both offers, ready/confirm with a short lock, final review | Last-second offer changes (lock + re-confirm) |
| Notifications | Short toast, queue, auto-dismiss, priority | Spamming; stacking over important UI |
| Loading screen | Progress feedback, skip when loaded, tips | `ReplicatedFirst` script must remove default loading UI deliberately |
| Mobile controls | Large touch buttons near thumbs, context actions | Overlap with default thumbstick/jump; test on emulator |
| Spectator | Player name, next/prev, leave | Camera fights with other scripts |
| Donation (PLS DONATE style) | Booth owner, amounts, thank-you feedback | Using game passes/products correctly; no fake donation counts |

For each screen: list its states (loading, empty, error, normal) and design all of them.
