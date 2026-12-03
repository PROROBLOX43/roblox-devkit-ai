# Style sheets

Match the game, not a default. If the game already has assets, measure them (proportions, bevel size, palette, triangle density) and copy that.

| Style | Shapes | Detail | Materials | Typical tris (prop / hero) |
|---|---|---|---|---|
| Low-poly | Faceted, flat-shaded, chunky | Silhouette only | Flat colours or a small palette texture | 100–800 / 1–3k |
| Stylized | Exaggerated proportions, soft bevels | Hand-shaped forms, few loops | Gradients/hand-painted, limited PBR | 500–3k / 3–8k |
| Stud-style (classic Roblox) | Box-based, 1-stud grid | Studs/inlets as geometry or texture | Plastic/SmoothPlastic look, bright colours | 200–2k / 2–6k |
| Simulator | Rounded, toy-like, bold | Big readable shapes, glossy | Saturated colours, simple gradients | 300–2k / 2–6k |
| Cartoon | Squash-and-stretch shapes, thick outlines via geometry or texture | Expressive silhouette | Toon colours | 500–3k / 3–8k |
| Realistic | True-to-life proportions | Bevels, panel lines, normal maps | Full PBR (SurfaceAppearance) | 1–5k / 8–20k |
| Competitive FPS | Clean, readable at speed | Detail on what the player sees (viewmodel) | PBR, muted, clear team colours | 1–4k / 6–15k (viewmodel) |

These are starting points; the per-project budget in `.devkit.json` wins.

## Readability rules (all styles)

- Silhouette first: you should recognise the object from its shadow.
- Detail density matches importance: hero items carry the detail, background stays simple.
- Interactive things look interactive (handles, buttons, glow strips) and are big enough for touch players.
- Keep a consistent bevel width and colour palette across a set.
