---
name: vehicle-systems
description: Build Roblox vehicles - cars, karts, bikes, boats and planes - with physics constraints, seats and input, network ownership, Blender-modelled bodies and wheels with correct pivots, tuning, and exploit-aware server checks. Use for any driveable or rideable vehicle.
license: MIT
---

# Vehicle systems

## Model (Blender, see `blender-assets`)

- Body, wheels (each a separate object, pivot at the axle centre), steering parts separate; scale in studs.
- Export one combined file; in Studio keep the hierarchy: `Vehicle/Body`, `Vehicle/Wheels/FL...`, `Vehicle/Seat`.

## Physics setup (constraints, not CFrame hacks)

- Chassis: one root part (invisible box) with the body mesh welded to it, `Massless` decorative parts.
- Wheels: `HingeConstraint` (motor for drive) or `CylindricalConstraint` (suspension + rotation); suspension via `SpringConstraint`/`PrismaticConstraint`.
- Steering: `HingeConstraint` servo on the front wheel attachments.
- Seat: `VehicleSeat` for simple vehicles (Throttle/Steer properties), or a regular `Seat` plus your own input controller for custom handling.
- Collision: simple hull/box on the body; wheels as cylinders.

## Control and networking

- When a player sits, give the driver **network ownership** of the vehicle (`SetNetworkOwner(player)`) so driving feels responsive; reset to server (`nil`) when they leave.
- Client reads input (keyboard, gamepad triggers, touch buttons), applies motor targets to constraints.
- Server validates what it cares about: max speed (check `AssemblyLinearVelocity` occasionally), vehicle stays in bounds, only the seated player drives, spawning/despawning limits per player.

## Tuning checklist

Max speed, acceleration, braking, turn radius at speed, suspension stiffness/damping, centre of mass low (heavier invisible root), friction on wheels. Test on slopes, bumps and at max speed; record what you changed.

## Test

Playtest: enter/exit works repeatedly, no flipping on gentle turns, network ownership switches correctly (check with two clients), wheels rotate around their axles (pivot check), no parts left behind after despawn.
