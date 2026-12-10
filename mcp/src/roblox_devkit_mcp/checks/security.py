"""Static security audit for Roblox code.

Heuristic by design: it reads code, it doesn't run it. Each rule targets a real, common exploit
path (trusting the client, unsafe purchases, dupes, backdoors) and says how to fix it. A clean
report means "none of these patterns were found", never "this game can't be exploited".
"""
from __future__ import annotations

import re
from typing import List

from ..findings import Finding
from ..luau_text import find_local_function, function_at, line_of, line_text
from ..project import Project, Script

# Values a client must never decide.
SENSITIVE_PARAM = re.compile(
    r"^(amount|amt|price|cost|damage|dmg|coins?|cash|money|gold|gems?|currency|reward|xp|exp|health|hp|"
    r"value|quantity|qty|count|stat|level|speed|points?|score|balance)$", re.I)
VALIDATION_HINT = re.compile(
    r"\b(typeof|type|tonumber|assert|math\.clamp|RemoteGuard|t\.\w+|validate\w*|check\w*|isA|IsA|"
    r"table\.find|FindFirstChild|IsDescendantOf)\s*\(", re.I)
RATE_HINT = re.compile(r"\b(os\.clock|tick|time|os\.time|cooldown|debounce|lastFire|last\w*Time|RateLimit|"
                       r"rateLimit|RemoteGuard|throttle)\b", re.I)
PERMISSION_HINT = re.compile(r"\b(UserId|GetRankInGroup|GetRoleInGroup|IsAdmin|isAdmin|Admins?\b|admins?\b|"
                             r"HasPermission|hasPermission|CreatorId|IsInGroup)\b")
DANGEROUS_REMOTE_NAME = re.compile(r"(give|add|set|grant)(money|coins?|cash|gems?|currency|item|xp|stat)|"
                                   r"admin|ban|kick|kill|teleportplayer|setrank", re.I)

HANDLER = re.compile(r"(\w[\w.\[\]\"']*)\s*\.\s*OnServerEvent\s*:\s*Connect\s*\(\s*(function\b|([A-Za-z_][\w.]*)\s*\))")
INVOKE = re.compile(r"(\w[\w.\[\]\"']*)\s*\.\s*OnServerInvoke\s*=\s*(function\b|([A-Za-z_][\w.]*))")

BACKDOOR_RULES = [
    (re.compile(r"\brequire\s*\(\s*\d{5,}\s*\)"), "error", "remote-require",
     "require() with a numeric asset id loads code that isn't in your game and can change at any time.",
     "Copy the module into your game (after reading it) or remove it."),
    (re.compile(r"\brequire\s*\(\s*(tonumber\s*\(|string\.|[A-Za-z_]\w*\s*\.\.)"), "error", "hidden-require",
     "require() with a value built at runtime, a classic way to hide a backdoor's asset id.",
     "Find out what it loads; remove it if you don't know."),
    (re.compile(r"\bloadstring\s*\("), "error", "loadstring",
     "loadstring() runs strings as code. With LoadStringEnabled on, any injected string becomes server code.",
     "Remove it and keep ServerScriptService.LoadStringEnabled off."),
    (re.compile(r"\bgetfenv\s*\([^)]*\)\s*\["), "error", "fenv-lookup",
     "Globals fetched through getfenv()[...] hide calls like require from searches.", "Remove it."),
    (re.compile(r"\b(get|set)fenv\s*\("), "warning", "fenv",
     "getfenv/setfenv tampers with environments and disables Luau optimizations.", "Remove it."),
]
WEBHOOK = re.compile(r"discord(app)?\.com/api/webhooks", re.I)
YIELD = re.compile(r"\b(task\.wait|wait)\s*\(|:\s*\w+Async\s*\(|:\s*WaitForChild\s*\(|:\s*InvokeClient\s*\(")
GRANT = re.compile(r"(:\s*(Set|Update|Increment)Async|\.Value\s*[+\-]?=|\+=|-=|Clone\(\)|:\s*Add\w*\s*\(|"
                   r"\.Owned\w*\s*\[|\bgrant\w*\s*\(|\bgive\w*\s*\()", re.I)
LOCK_HINT = re.compile(r"\b(busy|processing|inProgress|pending|locked|lock|debounce|mutex)\b|\[\s*\w+\s*\]\s*=\s*true",
                       re.I)
HTTP_CALL = re.compile(r":\s*(GetAsync|PostAsync|RequestAsync)\s*\(")
DISTANCE_HINT = re.compile(r"Magnitude|DistanceFromCharacter|GetPartsInPart|GetPartBoundsInRadius|Raycast|"
                           r"PickupRange|MaxRange|range", re.I)


def _finding(script: Script, line: int, severity: str, rule: str, message: str, fix: str) -> Finding:
    return Finding(severity=severity, rule=rule, message=message, where=script.where, line=line,
                   snippet=line_text(script.source, line)[:160], fix=fix)


def _handler_function(script: Script, match: re.Match):
    code = script.code
    if match.group(2).startswith("function"):
        return function_at(code, match.start(2))
    name = match.group(3).split(".")[-1]
    return find_local_function(code, name)


def _applies_value(body: str, param: str):
    """Index in body where a client value is applied to state (money, health, stats, saves), else None."""
    p = re.escape(param)
    patterns = [
        r"[+\-*]=\s*" + p + r"\b",  # coins += amount
        r"\.(Value|Health)\s*=\s*[^\n]*\b" + p + r"\b",  # stat.Value = stat.Value + amount
        r":\s*(Increment|Set|Update)Async\s*\([^)\n]*\b" + p + r"\b",  # store:IncrementAsync(key, amount)
        r"TakeDamage\s*\(\s*" + p + r"\b",  # humanoid:TakeDamage(damage)
        r"\[[^\]\n]+\]\s*=\s*[^\n]*\b" + p + r"\b",  # data.Coins = data.Coins + amount / data[k] = amount
        r"\.\w+\s*=\s*[^\n=]*[+\-*]\s*" + p + r"\b",  # data.Coins = data.Coins + amount
    ]
    hits = [m.start() for pat in patterns for m in [re.search(pat, body)] if m]
    return min(hits) if hits else None


def _audit_handler(script: Script, remote: str, line: int, func, kind: str, out: List[Finding]) -> None:
    if func is None:
        return
    body = func.body
    client_params = func.params[1:]  # first param is always the player
    name = remote.split(".")[-1].strip("\"'[]")

    if client_params and not VALIDATION_HINT.search(body):
        out.append(_finding(script, line, "warning", "remote-unvalidated-args",
                            f"{kind} '{name}' uses client arguments ({', '.join(client_params)}) without any type "
                            "or range check. Exploiters can send any value: wrong types, NaN, huge numbers, "
                            "other players' objects.",
                            "Check each argument with typeof()/math.clamp/allow-lists before using it, "
                            "or wrap the remote with a validator such as RemoteGuard."))

    for param in client_params:
        if not SENSITIVE_PARAM.match(param):
            continue
        use = _applies_value(body, param)
        if use is not None:
            out.append(_finding(script, line_of(script.code, func.start + use), "error",
                                "client-authoritative-value",
                                f"{kind} '{name}' applies the client-sent '{param}' directly. A client can send "
                                "any number here (infinite money, one-hit kills).",
                                f"Compute '{param}' on the server (price tables, weapon stats) and only accept "
                                "an id or choice from the client."))
            break

    writes_state = re.search(r"(:\s*(Set|Update|Increment)Async|\.Value\s*[+\-]?=|\+=|-=|TakeDamage|:Destroy\(|"
                             r"\.Parent\s*=|Clone\(\))", body)
    if writes_state and not RATE_HINT.search(body):
        out.append(_finding(script, line, "warning", "remote-no-rate-limit",
                            f"{kind} '{name}' changes game state but has no cooldown or rate limit. Spamming it "
                            "can dupe rewards or lag the server.",
                            "Track the last call time per player (os.clock()) and ignore calls that come too fast."))

    grant = GRANT.search(body)
    first_yield = YIELD.search(body)
    if grant and first_yield and first_yield.start() < grant.start() and not LOCK_HINT.search(body):
        out.append(_finding(script, line_of(script.code, func.start + first_yield.start()), "warning",
                            "yield-before-grant",
                            f"{kind} '{name}' waits ({first_yield.group(0).strip()}...) before it grants or saves. "
                            "A player can fire it again while the first call is waiting, so both calls pass the "
                            "same checks and the reward is given twice (a dupe).",
                            "Mark the player as busy before the first wait (busy[player] = true) and clear it "
                            "when done, or do every check and the grant without yielding in between."))

    for m in HTTP_CALL.finditer(body):
        args = body[m.end():m.end() + 200].split("\n")[0]
        used = [p for p in client_params if re.search(r"\b" + re.escape(p) + r"\b", args)]
        if used:
            out.append(_finding(script, line_of(script.code, func.start + m.start()), "error",
                                "client-controlled-http",
                                f"{kind} '{name}' passes the client-sent '{used[0]}' into HttpService:{m.group(1)}. "
                                "A client can make your server call any URL or send any body, using your "
                                "game's HTTP quota and anything the request carries.",
                                "Build URLs and bodies on the server from fixed values; accept only an id or "
                                "choice from the client and look it up."))
            break

    if DANGEROUS_REMOTE_NAME.search(name) and not PERMISSION_HINT.search(body):
        out.append(_finding(script, line, "error", "remote-missing-permission",
                            f"Remote '{name}' looks like a privileged action but its handler never checks who's "
                            "calling. Any player can fire it.",
                            "Check the caller's UserId (or group rank) against an allow-list on the server first."))


def _audit_script(script: Script, out: List[Finding]) -> None:
    code = script.code

    for pattern, severity, rule, message, fix in BACKDOOR_RULES:
        for m in pattern.finditer(code):
            out.append(_finding(script, line_of(code, m.start()), severity, rule, message, fix))
    for m in WEBHOOK.finditer(script.source):
        out.append(_finding(script, line_of(script.source, m.start()), "warning", "discord-webhook",
                            "A Discord webhook URL is in the code. Anyone who gets the place can read and abuse it, "
                            "and Discord blocks most Roblox webhook traffic.",
                            "Move webhooks behind your own proxy and keep secrets in Secrets Store / HttpService:GetSecret."))

    if script.context == "server":
        for m in HANDLER.finditer(code):
            _audit_handler(script, m.group(1), line_of(code, m.start()), _handler_function(script, m),
                           "RemoteEvent", out)
        for m in INVOKE.finditer(code):
            _audit_handler(script, m.group(1), line_of(code, m.start()), _handler_function(script, m),
                           "RemoteFunction", out)
        for m in re.finditer(r":\s*InvokeClient\s*\(", code):
            out.append(_finding(script, line_of(code, m.start()), "warning", "invoke-client",
                                "Server calls RemoteFunction:InvokeClient. A client can error or never return, "
                                "which errors or hangs this server thread.",
                                "Use a RemoteEvent and let the client reply with another event, with a timeout."))
        _audit_purchases(script, out)
        _audit_datastores(script, out)
        _audit_server_trust(script, out)
        for m in re.finditer(r"\.Name\s*==\s*\"", code):
            ctx = script.source[max(0, m.start() - 200):m.end() + 200]
            if re.search(r"admin|owner|mod|ban|kick|permission", ctx, re.I):
                out.append(_finding(script, line_of(code, m.start()), "warning", "name-based-permission",
                                    "Permission check by player name. Names can change, and a new account can "
                                    "take an old name.",
                                    "Compare player.UserId against a list of user ids instead."))

    if script.context == "client":
        for m in re.finditer(r":\s*FireServer\s*\(([^)]*)\)", code):
            raw = script.source[m.start(1):m.end(1)]
            if re.search(r"\b(price|cost|damage|dmg|reward|amount)\b", raw, re.I):
                out.append(_finding(script, line_of(code, m.start()), "warning", "client-sends-sensitive-value",
                                    "The client sends a price/damage/reward value to the server. If the server "
                                    "trusts it, exploiters can change it.",
                                    "Send only what the player chose (an item id, a target) and let the server "
                                    "look up the numbers."))


def _audit_server_trust(script: Script, out: List[Finding]) -> None:
    """Server code that trusts data or physics the client controls."""
    code = script.code
    if re.search(r":\s*GetJoinData\s*\(", code) and "TeleportData" in code:
        m = re.search(r"TeleportData", code)
        out.append(_finding(script, line_of(code, m.start()), "warning", "teleport-data-trust",
                            "The server reads TeleportData from GetJoinData(). That data travels through the "
                            "player's client during the teleport, so an exploiter can change it (rank, coins, "
                            "unlocked items).",
                            "Only use TeleportData for harmless things like a spawn choice. Pass anything that "
                            "matters through MemoryStoreService or DataStores keyed by UserId, or sign it."))

    for m in re.finditer(r"\.\s*Touched\s*:\s*Connect\s*\(\s*function\b", code):
        func = function_at(code, m.start() + m.group(0).index("function"))
        if not func:
            continue
        hurt = re.search(r"TakeDamage\s*\(|\.Health\s*=|\.Health\s*-=|BreakJoints\s*\(", func.body)
        if hurt and not DISTANCE_HINT.search(func.body):
            out.append(_finding(script, line_of(code, func.start + hurt.start()), "warning",
                                "touch-damage-unchecked",
                                "Damage is dealt from a Touched event with no distance check. Characters are "
                                "simulated by their own client, so exploiters can fire touches from anywhere "
                                "(kill auras, hitting players across the map).",
                                "Check the distance between the attacker and the target on the server (and a "
                                "cooldown) before applying damage, or use server-side hit detection."))

    for m in re.finditer(r":\s*SetNetworkOwner\s*\(\s*([A-Za-z_][\w.]*)\s*\)", code):
        if m.group(1) == "nil":
            continue
        out.append(_finding(script, line_of(code, m.start()), "info", "client-network-ownership",
                            f"A player ({m.group(1)}) is given network ownership of a part. Their client now "
                            "decides its position and velocity, and exploiters can teleport or fling it.",
                            "Fine for vehicles and things the player controls. Never use that part's position "
                            "or speed for scoring, damage, win conditions or anti-cheat without a server check."))


def _audit_purchases(script: Script, out: List[Finding]) -> None:
    code = script.code
    m = re.search(r"\.ProcessReceipt\s*=\s*(function\b|([A-Za-z_]\w*))", code)
    if m:
        func = function_at(code, m.start(1)) if m.group(1).startswith("function") else \
            find_local_function(code, m.group(2))
        line = line_of(code, m.start())
        if func:
            if "NotProcessedYet" not in func.body:
                out.append(_finding(script, line, "error", "receipt-never-retries",
                                    "ProcessReceipt never returns NotProcessedYet. If granting or saving fails, the "
                                    "player is charged and gets nothing, and Roblox won't retry.",
                                    "Return NotProcessedYet whenever the grant or save fails (and when the player "
                                    "has left); return PurchaseGranted only after saving."))
            if "PurchaseGranted" in func.body and not re.search(r"(Set|Update)Async|save|Save|profile", func.body):
                out.append(_finding(script, line, "warning", "receipt-not-saved",
                                    "ProcessReceipt grants the purchase without saving first. A server crash right "
                                    "after can lose a paid item.",
                                    "Save the player's data (or record the PurchaseId) before returning PurchaseGranted."))
            if "PurchaseId" not in func.body:
                out.append(_finding(script, line, "warning", "receipt-no-dedupe",
                                    "ProcessReceipt never looks at receiptInfo.PurchaseId, so a retried receipt "
                                    "can be granted twice.",
                                    "Store handled PurchaseIds in the player's data and skip duplicates."))
    for m in re.finditer(r"PromptProductPurchaseFinished", code):
        out.append(_finding(script, line_of(code, m.start()), "error", "grant-on-prompt-finished",
                            "Developer products granted from PromptProductPurchaseFinished. That event isn't "
                            "proof of payment and doesn't retry.",
                            "Grant developer products only in MarketplaceService.ProcessReceipt."))


def _audit_datastores(script: Script, out: List[Finding]) -> None:
    code = script.code
    calls = list(re.finditer(r":\s*(GetAsync|SetAsync|UpdateAsync|IncrementAsync|RemoveAsync)\s*\(", code))
    for m in calls:
        start = max(0, m.start() - 300)
        window = code[start:m.start()]
        if not re.search(r"\bpcall\s*\(|\bxpcall\s*\(|\bretry\w*\s*\(|\bwithRetry\b", window + code[m.start():m.end() + 5]):
            out.append(_finding(script, line_of(code, m.start()), "warning", "datastore-no-pcall",
                                f"{m.group(1)} isn't wrapped in pcall. DataStore calls fail regularly (throttling, "
                                "outages) and an error here can lose data or break the join flow.",
                                "Wrap it in pcall and retry with backoff; don't overwrite data after a failed load."))
            break
    if re.search(r":\s*GetAsync\s*\(", code) and re.search(r":\s*SetAsync\s*\(", code) and \
            not re.search(r"UpdateAsync|ProfileStore|ProfileService|SafeStore|lock", code, re.I):
        m = re.search(r":\s*SetAsync\s*\(", code)
        out.append(_finding(script, line_of(code, m.start()), "warning", "datastore-race",
                            "Player data is read with GetAsync and written with SetAsync with no session lock. "
                            "Joining a second server quickly can duplicate items or roll back progress.",
                            "Use UpdateAsync with a session lock (e.g. SafeStore or ProfileStore)."))


def audit(project: Project) -> List[Finding]:
    out: List[Finding] = []
    for script in project.scripts:
        _audit_script(script, out)
    if not any(s.context == "server" for s in project.scripts) and project.scripts:
        out.append(Finding("info", "no-server-scripts", "No server scripts found, so remote handlers couldn't be "
                           "audited. Point the tool at the whole project.", project.rojo_project or "."))
    return out
