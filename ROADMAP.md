# Roadmap

Plans, not promises. Open an issue to discuss any of them.

## 0.2
- Run every Studio MCP workflow in the skills against a live Studio session and fix what differs.
- Same for the Blender Lab MCP add-on.
- luau-lsp type checking in CI with the Roblox definitions.
- Playtest the examples in Studio and record what was verified in each README.

## Later
- More example systems: inventory with trading, NPC behaviour, a quest chain.
- A `.rbxl` (binary place) reader so place files don't need to be saved as `.rbxlx`.
- More security rules (RemoteFunction return trust, unsafe `HttpService` use) with fixtures.
- Measured performance baselines on real devices to replace the default asset budgets.
