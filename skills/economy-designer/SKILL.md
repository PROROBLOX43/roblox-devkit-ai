---
name: economy-designer
description: Design Roblox game economies and monetization - currencies, sources and sinks, progression pacing, prices, game passes, developer products, subscriptions, battle passes and rewards - fairly, within Roblox policy (paid random item odds, PolicyService) and secured on the server. Use when pricing items, balancing progression, or planning monetization.
license: MIT
---

# Economy designer

## Model the loop first

1. List **sources** (how players earn: playtime, rounds, quests, daily rewards, selling) and **sinks** (upgrades, consumables, cosmetics, fees, rebirths).
2. Estimate earn rate per minute for a new, mid and late player. Set prices as "minutes of play": first upgrade within the first session, a long-term goal measured in days.
3. Make sure sinks scale with sources so currency doesn't inflate. Track with AnalyticsService economy events (source/sink, amount, item).
4. Write the table in a config module (server-authoritative) so balancing is a data change, not a code change.

## Monetization that players don't resent

- **Game passes**: permanent perks (VIP area, 2× currency cap, extra slot). Price by value and genre norms; avoid pay-to-win in competitive modes.
- **Developer products**: consumables (currency packs, revives, boosts). Bundle discounts; always show exactly what you get.
- **Subscriptions / battle pass**: clear free track; premium value obvious; no FOMO tricks aimed at kids.
- Rewards for free players too: the game must be fun without paying.

## Policy (must)

- **Paid random items** (bought with Robux, or with currency bought with Robux) must show **all possible outcomes and their actual numerical odds** before purchase.
- Use **`PolicyService`** to check whether a player may access paid random items and other restricted features in their region/age, and follow its answer.
- Follow Roblox's monetization and community standards; no misleading prices or fake scarcity.

## Implementation hooks

Server-side prices and grants (`data-persistence` for ProcessReceipt), validated purchase remotes (`network-security`), clear shop UI with prices and contents (`ui-designer`). Verify every purchase path in a playtest with test purchases.
