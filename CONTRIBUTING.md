# Contributing

Thanks for helping. Bug reports, new checks, better skills and examples are all welcome.

## Set up

```bash
git clone https://github.com/PROROBLOX43/roblox-devkit-ai
cd roblox-devkit-ai
claude plugin marketplace add .
claude plugin install roblox-devkit-ai@roblox-devkit
```

Optional tools for the full test run: StyLua (`npm i -g @johnnymorganz/stylua-bin` or Rokit), Rojo and Selene.

## Run the tests

```bash
python -m pytest mcp/tests tests        # or: python -m unittest discover -s mcp/tests
claude plugin validate .
```

Tests that need StyLua or Rojo skip themselves when the tool isn't installed. CI installs them.

## What a good change looks like

- **New check:** add the rule in `mcp/src/roblox_devkit_mcp/checks/`, a case to the vulnerable fixture that
  triggers it, and make sure the clean fixture and every example still produce zero findings. Each finding needs
  a plain-language `message` and a concrete `fix`.
- **Skill changes:** keep `SKILL.md` short and move detail into `references/`. Only document tools and APIs you
  have checked exist. Luau code blocks must parse (the tests run them through StyLua).
- **Examples:** must pass StyLua, build with Rojo and get READY from `release_validate`. Say in the README what
  was and wasn't tested in Studio.
- No hard-coded personal paths, API keys or machine-specific ports. No telemetry, obfuscated code or new
  dependencies without a clear reason.

## Pull requests

Keep them focused, describe what you tested, and add a line to `CHANGELOG.md` under "Unreleased".
By contributing you agree that your work is released under the MIT license.
