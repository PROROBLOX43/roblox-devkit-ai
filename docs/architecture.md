# Architecture

```mermaid
flowchart TB
  U([You]) --> CC[Claude Code]
  subgraph Plugin[Roblox DevKit AI plugin]
    SK[19 skills<br/>how to work]
    AG[15 agents<br/>orchestrator + specialists]
    HK[PostToolUse hook<br/>Luau syntax + backdoor check]
    DK[DevKit MCP server<br/>14 file-based tools]
  end
  CC --> SK & AG
  CC -->|Write / Edit .luau| HK
  CC --> DK
  CC --> RS[Roblox Studio MCP<br/>built into Studio]
  CC --> BM[Blender MCP<br/>Blender Lab add-on]
  DK --> FS[(Project files<br/>Rojo, .luau, .rbxlx, FBX/GLB)]
  DK -.optional.-> EXT[Rojo · StyLua · Selene · luau-lsp]
  RS --> ST[(Open place in Studio)]
  BM --> BL[(Blender scene)]
  BL -->|one combined FBX| FS
  FS -->|Rojo sync / Import 3D| ST
```

## Pieces

**Skills** (`skills/*/SKILL.md`) are the knowledge: the lifecycle, Luau standards, security rules, UI system,
asset pipeline, release gate. Claude loads them when a task matches their description. `roblox-dev` is the entry
point and routes to the others.

**Agents** (`agents/*.md`) are specialists with narrower tools. `devkit-orchestrator` splits big jobs between them.
Reviewers can't write: `security-auditor` and `qa-tester` have no Write/Edit, and `performance-engineer` and
`release-manager` have no Write, so an audit can't quietly change code.

**Hook** (`hooks/luau_check.py`) runs after every Write/Edit of a `.luau`/`.lua` file. It reports StyLua parse
errors and backdoor patterns (`require(<id>)`, `loadstring`, `getfenv`/`setfenv`) straight back to Claude, and stays
silent when the file is clean.

**DevKit MCP server** (`mcp/`) holds the checks that need real code rather than instructions: parsing projects and
place files, the security and performance rules, asset inspection, snapshots and the release gate. See
[mcp-tools.md](mcp-tools.md).

**Studio MCP and Blender MCP** are external. The DevKit only documents and routes to the tools they really
expose; it doesn't wrap or reimplement them.

## Data flow for a typical feature

1. `project_analyze` and Studio's `search_game_tree` to understand what exists.
2. `project_snapshot create` before large edits on disk.
3. Code written on disk (Rojo) or in Studio (`multi_edit`); the hook checks each saved file.
4. `luau_lint`, `remote_security_audit`, `performance_report`.
5. Playtest through Studio MCP (`start_stop_play`, `get_console_output`, `screen_capture`).
6. `project_snapshot compare` to report exactly what changed.
