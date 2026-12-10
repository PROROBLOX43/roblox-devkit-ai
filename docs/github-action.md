# GitHub Action

Runs the DevKit checks (structure, lint, security, performance, naming, dependencies, release hygiene) on a
repository. It needs no Claude, no API key and no network beyond installing Python packages.

```yaml
name: DevKit audit
on: [push, pull_request]
jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: PROROBLOX43/roblox-devkit-ai@v0.2.0
        with:
          path: .
```

## Inputs

| Input | Default | Meaning |
| --- | --- | --- |
| `path` | `.` | Folder to audit, relative to the repository root: a Rojo project, a folder of `.luau`/`.lua` files, or a folder with `.rbxlx`/`.rbxmx` files |
| `fail-on` | `error` | Lowest severity that fails the job: `error`, `warning` or `never` |
| `annotations` | `true` | Show findings on the lines of pull requests (findings in place files have no line to point at and appear as general annotations) |
| `python-version` | `3.12` | Python used to run the checks |

## Outputs

| Output | Meaning |
| --- | --- |
| `verdict` | `READY` or `NOT READY` |
| `report` | Path of the Markdown report on the runner (it is also added to the job summary) |

## Notes

- Selene, StyLua and luau-lsp aren't run by the Action. Run them in their own steps if you use them.
- `.rbxl` (binary) place files can't be read yet; save as `.rbxlx` or keep scripts in Rojo files.
- The checks are static and heuristic. A clean report means none of the known patterns were found, not that the
  game can't be exploited.
- Run it locally with `python scripts/devkit_report.py <path> --fail-on error`.
