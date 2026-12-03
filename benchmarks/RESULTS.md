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
