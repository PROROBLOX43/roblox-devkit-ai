# Benchmarks

Real measurements from this repository, with the commands to reproduce them. No synthetic or borrowed numbers.

## Context cost

From `claude plugin details roblox-devkit-ai@roblox-devkit` (Claude Code 2.1.335) after installing the plugin:

| What | Tokens |
| --- | --- |
| Always loaded (skill and agent descriptions) | ~2,647 per session |
| Largest skill when used (`roblox-dev`) | ~1,100 |
| Typical skill when used | ~360–860 |
| Typical agent when used | ~180–220 (orchestrator ~500) |
| Hook | 0 (runs outside the model) |
| MCP tool schemas | resolved at runtime; not counted by `plugin details` |

These are Claude Code's own estimates and may differ from actual usage.

## Tool speed

```
python scripts/benchmark.py --runs 7 --out benchmarks/RESULTS.md
```

Latest run ([RESULTS.md](RESULTS.md)):

DevKit 0.1.0, Python 3.13.18, Linux x86_64, 2 CPUs, 7 runs each, external tools off.

| Tool | Target | Median (ms) | Slowest (ms) |
| --- | --- | ---: | ---: |
| `project_analyze` | vulnerable-game (7 scripts) | 1.0 | 1.6 |
| `project_validate` | vulnerable-game (7 scripts) | 1.1 | 1.4 |
| `luau_lint` | vulnerable-game (7 scripts) | 1.0 | 1.4 |
| `remote_security_audit` | vulnerable-game (7 scripts) | 1.7 | 3.5 |
| `performance_report` | vulnerable-game (7 scripts) | 1.0 | 1.2 |
| `naming_convention_check` | vulnerable-game (7 scripts) | 0.7 | 0.9 |
| `dependency_audit` | vulnerable-game (7 scripts) | 1.0 | 1.1 |
| `release_validate` | vulnerable-game (7 scripts) | 2.4 | 7.7 |
| `project_analyze` | demo-game (8 scripts) | 4.3 | 4.5 |
| `project_validate` | demo-game (8 scripts) | 4.6 | 4.9 |
| `luau_lint` | demo-game (8 scripts) | 4.9 | 5.0 |
| `remote_security_audit` | demo-game (8 scripts) | 7.7 | 8.0 |
| `performance_report` | demo-game (8 scripts) | 3.0 | 4.6 |
| `naming_convention_check` | demo-game (8 scripts) | 0.7 | 0.8 |
| `dependency_audit` | demo-game (8 scripts) | 2.6 | 2.8 |
| `release_validate` | demo-game (8 scripts) | 8.1 | 8.2 |
| `asset_export_validate` | Coin.glb | 0.1 | 0.2 |
| `asset_budget_check` | Coin.glb | 0.2 | 0.2 |
| `asset_export_validate` | Kart.fbx | 0.1 | 0.1 |
| `asset_budget_check` | Kart.fbx | 0.2 | 0.2 |
| `devkit_doctor` | - | 31.1 | 37.8 |

These times cover the DevKit's own code only (Selene, StyLua and luau-lsp off), on small projects. Larger games
scale roughly with the number and size of scripts; the tools load the project fresh on every call.
