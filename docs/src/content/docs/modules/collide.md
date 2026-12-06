---
title: "Collide modules"
description: "Crate collision, capturing buildings by entering them, sticky bombs and AdvancedCollide."
status: verified
verifiedAt: d3d3edba8
sources:
  - GeneralsMD/Code/GameEngine/Source/GameLogic/Object/Collide/CrateCollide/CrateCollide.cpp
  - GeneralsMD/Code/GameEngine/Source/GameLogic/Object/Collide/CrateCollide/StickyBombCrateCollide.cpp
  - GeneralsMD/Code/GameEngine/Include/GameLogic/Module/StickyBombCrateCollide.h
  - GeneralsMD/Code/GameEngine/Include/GameLogic/Module/StickyBombUpdate.h
  - GeneralsMD/Code/GameEngine/Source/GameLogic/Object/Update/StickyBombUpdate.cpp
  - GeneralsMD/Code/GameEngine/Source/GameLogic/Object/Collide/AdvancedCollide.cpp
  - GeneralsMD/Code/GameEngine/Include/GameLogic/Module/CaptureBuildingCrateCollide.h
  - GeneralsMD/Code/GameEngine/Source/GameLogic/Object/Collide/CrateCollide/CaptureBuildingCrateCollide.cpp
  - GeneralsMD/Code/GameEngine/Source/Common/RTS/ActionManager.cpp
  - GeneralsMD/Code/GameEngine/Source/GameLogic/AI/AIStates.cpp
sidebar:
  order: 5
---

## CrateCollide

Added new parameters for all CrateCollide modules:

* `AllowNeutralPlayer = No` - (Crate can be picked up by objects of the neutral player.)
* `AllowPickAboveTerrain = No` - (Crate can be picked up while it is above the ground. Without it, only `BuildingPickup` structures can pick up a crate in the air.)

## CaptureBuildingCrateCollide

**New in this fork.**

Put it on a unit, like the saboteur's `Sabotage...CrateCollide` modules, to capture a neutral or enemy structure by walking into it. The unit is used up and the structure changes to its owner.

- Hovering a structure it can capture shows the saboteur's cursor (enter aggressively); a right click sends the unit in. A building it only touches on the way is not captured.
- Structures with `KindOf NO_COLLIDE` (pads such as `TechReinforcementPad`) are captured when the unit reaches their center. This fork fixes the same case for saboteurs, which used to stop on such a building and do nothing.
- The unit gives the order with its `VoiceEnterHostile` line on enemy structures and `VoiceGarrison` on neutral ones.
- Command buttons with `Command = SABOTAGE_BUILDING`, and scripts that use them, work with it too.
- The captured structure cancels and refunds its production and kicks out the units inside it (caves and tunnels keep theirs). Booby traps on it go off first.
- Allied structures, structures with `KindOf IMMUNE_TO_CAPTURE`, ones under construction or being sold, and undetected stealthed ones are never captured. A garrisonable building with units inside cannot be captured either (it would return to its old owner when they leave).
- The player who loses the structure hears the EVA event `BuildingStolen` and gets a radar ping. The player who captures it hears `BuildingCaptured` and gets a radar ping at the building.

```ini
Behavior = CaptureBuildingCrateCollide ModuleTag_Capture
  CaptureEnemy = Yes               ; Enemy structures can be captured.
  CaptureNeutral = Yes             ; Structures of players we are neutral to (civilians, the neutral player) can be captured.
  NeutralRequiresCapturable = Yes  ; Non-enemy structures need KindOf CAPTURABLE, the same rule as the infantry capture power.
  ;RequiredKindOf / ForbiddenKindOf ; Narrow the structures further (from CrateCollide).
  ;ExecuteFX = <FXList>             ; Played on the structure when it is captured.
End
```

The module sets `BuildingPickup = Yes` and `AllowNeutralPlayer = Yes` itself; leave them out.

`BuildingCaptured` is a new EVA event. It plays nothing until `Eva.ini` has an entry for it:

```ini
EvaEvent BuildingCaptured
  Priority = 4
  TimeBetweenChecksMS = 0
  ExpirationTimeMS = 5000
  SideSounds
    Side = America
    Sounds = <sound from the audio INI>
  End
End
```

## StickyBombCrateCollide

**New in this fork.**

CrateCollide module to apply sticky bombs to objects. Can be used with pickup crates or projectiles.

Example:
```ini
Behavior = StickyBombCrateCollide ModuleTag_419
   NeedsTarget = No ; Only the intended target object (AI goal object, or projectile target) triggers it, not anything that just collides
   StickyBombObject = <Object with StickyBombUpdate>  ; The object to create
   AllowMultiCollide = No ; If No, the module triggers only once (a failed chance roll also uses it up)
   ShowInfiltrationEvent = No  ; If enabled, shows a radar event for the target player
   ChanceToTriggerPercent = 100%  ; Chance to create the StickyBombObject.
End
```

Example to use on a Missile or DumbProjectile to apply a sticksBomb to the target:
```ini
Behavior = StickyBombCrateCollide ModuleTag_419
  RequiredKindOf = STRUCTURE
  ForbiddenKindOf = VEHICLE INFANTRY
  BuildingPickup = Yes
  ExecuteFX = FX_SniperDroneTargetTracerPingFX
  AllowNeutralPlayer = Yes
  AllowPickAboveTerrain = Yes
  NeedsTarget = Yes
  StickyBombObject = Lazr_SniperDroneTargetTracerStickyBomb
End

; Needs separate modules for Building/Unit collisions
Behavior = StickyBombCrateCollide ModuleTag_420
  ;RequiredKindOf = VEHICLE INFANTRY
  ForbiddenKindOf = STRUCTURE
  BuildingPickup = No
  ExecuteFX = FX_SniperDroneTargetTracerPingFX
  AllowNeutralPlayer = Yes
  AllowPickAboveTerrain = Yes
  NeedsTarget = Yes
  StickyBombObject = Lazr_SniperDroneTargetTracerStickyBomb
End
```

## StickyBombUpdate

Added new parameters to customize the 2D anim visuals:

* `Animation2DBase = <entry from Animation2D.ini>` - (2D anim for the background bomb visuals, shown on remote and timed bombs. Default: the retail `BombRemote` icon.)
* `Animation2DTimed = <entry from Animation2D.ini>` - (2D anim for the foreground/timer visuals; used when the bomb object has a `LifetimeUpdate`. Default: the retail `BombTimed` icon.)
* `ShowTimer = Yes` - (Set to No to treat timed bombs like remote bombs: only the base animation is shown.)

Note: Setting `Animation2DBase` or `Animation2DTimed` to `None` will hide them.

## AdvancedCollide

**New in this fork.**
A collide module with more versatile parameters

* `CollideWeapon = <weapon entry>` - (Weapon to fire on collide, at the object we collide with)
* `OCL = <OCL entry>` - (OCL to create on collide)
* `FX = <FXList entry>` - (FX to play on collide)
* `FireOnce = No` - (Meant to trigger only once instead of on every collision. **Currently has no effect**: the module never records that it fired, so it triggers on every collision.)
* `CollideWithGround = No` - (trigger when hitting the ground)
* `CollideWithObjects = Yes` - (trigger when hitting objects)
* `RequiredStatus = <status list>` - (this object needs all of these statuses)
* `ForbiddenStatus = <status list>` - (this object must have none of these statuses)
* `TargetRequiredStatus = <status list>` - (the object we collide with needs all of these statuses)
* `TargetForbiddenStatus = <status list>` - (the object we collide with must have none of these statuses)
* `RequiredKindOf = <KindOf list>` - (required KindOf for the object we collide with)
* `ForbiddenKindOf = <KindOf list>` - (forbidden KindOf for the object we collide with)
* `ChanceToTriggerPercent = 100%` - (Chance to trigger effects on collide)
* `RollOnceForTrigger = No` - (Roll for trigger chance every time we collide, or only the first time (and then keep the result))

Note: This module allows to trigger effects when an object collides with the ground, e.g. when a projectile misses its target. The target checks (status, KindOf) only apply to object collisions; there is no check for allies or enemies.
