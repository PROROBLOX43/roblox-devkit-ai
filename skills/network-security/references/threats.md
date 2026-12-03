# Threat checklist

| Area | Exploit | Server-side defence |
|---|---|---|
| Remotes | Spam, wrong types, NaN/inf, huge strings/tables, extra args | Type/range/size checks, per-player rate limits, drop extra args |
| Currency | Client sends amount/price; negative values; overflow | Server prices; integers only; clamp; single EconomyService path |
| Inventory | Duplicate via double-fire, trade race, rejoin race | Server-generated unique ids; atomic operations; session-locked saves |
| Purchases | Granting on PromptPurchaseFinished; non-idempotent receipts | ProcessReceipt only; PurchaseId dedupe; save before PurchaseGranted |
| Damage | Client damage numbers; hits through walls; out of range | Server weapon stats; server raycast/LOS; range + cooldown checks |
| Cooldowns | Client-side timers | Server clock per player per action |
| Movement | Speed/fly/noclip/teleport (client owns physics) | Server sanity checks over time; rubber-band; anchored checkpoints for critical areas |
| Trading | Changing offer after accept; items moved mid-trade | Server trade session; lock + re-confirm; re-validate ownership at commit |
| Data | GetAsync/SetAsync race; defaults saved after failed load | UpdateAsync + session lock; never save after failed load |
| Admin | Name-based checks; unprotected admin remotes; free-model admin scripts | UserId allow-list on server per call; audit third-party scripts |
| Backdoors | require(assetId), loadstring, obfuscated free models, plugins injecting scripts | Remove; review all third-party code; LoadStringEnabled off |
| Information | Secrets/webhooks in scripts readable by anyone with the place | Secrets Store / HttpService:GetSecret; server-only storage |
| RemoteFunction | Client never returns from InvokeClient (server hangs) | Avoid InvokeClient; use events with timeouts |

Client-only cheats you can't fully stop (aimbots, ESP, auto-clickers): reduce the payoff (server rules, rate caps), detect statistically if it matters, and say so plainly in reports.
