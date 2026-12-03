# Vehicle starter: Blender go-kart + constraint rig

![Kart renders](blender/Kart_preview.png)

A go-kart modelled in Blender by a script, exported as **one combined FBX**, and a rig that turns the
imported model into a drivable kart with suspension, steering and rear-wheel drive.

## 1. The model (`blender/`)

`build_kart.py` builds the kart from code, so you can read and change every piece:

| Object | Triangles | Notes |
| --- | --- | --- |
| Body | 1,656 | Floor pan, nose, side pods, seat, steering wheel, engine, bumpers, axle housings, one mesh |
| WheelFL / WheelFR | 200 each | Pivot at the hub centre |
| WheelRL / WheelRR | 200 each | Wider rear tyres |

One material and one 256×32 palette texture for everything; UVs inside 0–1; every body piece overlaps
the floor pan and the axle housings reach the wheel hubs, so nothing floats. The
[blender-roblox-export](https://github.com/PROROBLOX43/blender-roblox-export) validator reported no issues.

```
blender --background --factory-startup --python blender/build_kart.py -- --out blender/export
```

`blender/export/` already contains the output: `Kart.fbx`, `Kart.blend`, `Kart.manifest.json`, the palette
and four renders.

## 2. Import into Studio

1. Avatar/Home tab → **Import 3D** → pick `blender/export/Kart.fbx`. Keep the defaults
   (World Forward: Front, World Up: Top, Scale Unit: Stud). It arrives as one Model with five MeshParts.
2. Move the Model into `Workspace.Vehicles` (this project creates the folder).

## 3. Run

`rokit install`, then `rojo serve` and connect, or `rojo build -o VehicleStarter.rbxlx`. Press Play, sit in
the kart and drive with WASD, a gamepad or the touch thumbstick.

## How the rig works

- `src/server/VehicleRig.luau` welds everything except the wheels to `Body`, then gives each wheel a
  `CylindricalConstraint` (slides along the car's up axis for suspension, spins about its right axis with
  `InclinationAngle = 90`) and a pre-loaded `SpringConstraint` sized from the car's mass.
- Directions come from where the wheels are, so it works whichever way the model faced when imported.
- It adds a `VehicleSeat` if the model has none, and gives the driver network ownership while seated.
- `src/client/VehicleController.client.luau` reads the seat's throttle/steer and sets the rear wheel motors
  and the front steering attachments. Steering eases in and softens at speed.
- All numbers are in `src/shared/VehicleConfig.luau`.

## Honest status

This rig follows Roblox's documented constraint behaviour, and Rojo builds the project. It has **not**
been driven in Studio as part of this repository's checks, so expect to tune `VehicleConfig`
(torque, spring stiffness) for your model. If the kart drives backwards on **W**, set `InvertDrive = true`.
