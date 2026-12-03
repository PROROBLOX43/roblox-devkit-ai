# Asset quality checklist

Run through this before export. The Roblox Export Kit add-on (github.com/PROROBLOX43/blender-roblox-export) automates the starred checks.

Geometry
- [ ] ★ Under 20,000 triangles per mesh, and inside the project budget
- [ ] ★ Nothing floating: every part touches what it's attached to (no gaps you can see light through)
- [ ] ★ Watertight where it should be (no open edges/holes), no zero-thickness meshes
- [ ] No overlapping duplicate faces, no interior faces nobody sees
- [ ] Bevel segments justified by style and size
- [ ] Normals point outward (check with Face Orientation overlay); smooth/flat shading intentional

Transforms
- [ ] ★ Scale and rotation applied; no negative scale
- [ ] ★ Pivots: moving parts at their rotation centre, props at base centre
- [ ] Sensible size in studs (compare with a 5-stud character)

UVs and materials
- [ ] ★ UVs exist where textures are used; one UV set; inside 0–1
- [ ] Texel density consistent across the set; texture size matches object size
- [ ] One material per mesh where possible (extra materials = extra MeshParts)
- [ ] ★ Texture files exist and get embedded

Organisation
- [ ] ★ Clear object names (`Car_Body`, `Car_Wheel_FL`), no `Cube.004`
- [ ] Collections/parents mirror how it'll be used in Roblox
- [ ] Collision plan noted (simple hull/box vs default)

Visual inspection
- [ ] Rendered front, back, left, right, top, 3/4 and looked at every image
- [ ] Joins zoomed in; no z-fighting, no visible seams that matter
- [ ] Matches the reference/brief and the rest of the game's style
