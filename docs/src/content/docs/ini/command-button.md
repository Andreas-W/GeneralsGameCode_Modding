---
title: "CommandButton.ini"
description: "New commands and command button options."
status: verified
verifiedAt: aec33a57c
sources:
  - Core/GameEngine/Include/GameClient/ControlBar.h
  - Core/GameEngine/Source/GameClient/GUI/ControlBar/ControlBar.cpp
  - Core/GameEngine/Source/GameClient/GUI/ControlBar/ControlBarCommand.cpp
  - Core/GameEngine/Source/GameClient/GUI/ControlBar/ControlBarMultiSelect.cpp
  - Core/GameEngineDevice/Source/W3DDevice/GameClient/GUI/Gadget/W3DPushButton.cpp
  - Core/GameEngine/Source/GameClient/GUI/GUICallbacks/ControlBarPopupDescription.cpp
  - GeneralsMD/Code/GameEngine/Source/GameLogic/AI/AIPlayer.cpp
  - Core/GameEngine/Source/GameClient/MessageStream/GUICommandTranslator.cpp
  - GeneralsMD/Code/GameEngine/Source/GameLogic/Object/Locomotor.cpp
  - GeneralsMD/Code/GameEngine/Source/GameLogic/Object/Object.cpp
sidebar:
  order: 30
---

This page documents new `CommandButton` command types and parameters.

## REVERSE_MOVE (New Command)

A new context command that orders the selected unit(s) to move to a clicked ground position **driving in reverse**, instead of turning around first.

* `Command = REVERSE_MOVE`

It works like `ATTACK_MOVE` (there is no `MOVE` command type): the player clicks the button, then clicks a target position on the terrain. The unit drives backwards along the whole path (no three-point turn), forcing reverse movement regardless of the [locomotor reverse heuristics](/GeneralsGameCode_Modding/ini/locomotor/#reverse-backwards-movement).

Example:
```ini
CommandButton Command_ReverseMove
  Command       = REVERSE_MOVE
  Options       = NEED_TARGET_POS
  TextLabel     = CONTROLBAR:ReverseMove
  ButtonImage   = SCReverseMove
  CursorName    = Move
  InvalidCursorName = GenericInvalid
End
```

Add the button to the unit's `CommandSet` like any other command button.

**Notes:**
* Requires a locomotor with `CanMoveBackwards = Yes` and an appearance that supports reversing (`FOUR_WHEELS`, `MOTORCYCLE`, `TREADS` or `OTHER`; not `HOVER`). The reverse speed and behavior are tuned via the [Locomotor backwards-movement parameters](/GeneralsGameCode_Modding/ini/locomotor/#reverse-backwards-movement).
* Plays the normal move voice response.
* A manual `REVERSE_MOVE` order forces reversing for the entire path, but by default only when the goal is behind the unit by more than the locomotor's `BackwardsMoveAngleThreshold`. The GameData flag [`ReverseMoveIgnoreAngleThreshold`](/GeneralsGameCode_Modding/ini/gamedata/#reverse-movement) makes a manual order reverse regardless of heading.

## RequiredUpgrade

`RequiredUpgrade = <UpgradeName>` makes a button wait for an upgrade. It works on every command type, including `PLAYER_UPGRADE` and `OBJECT_UPGRADE` buttons, whose `Upgrade` field is the upgrade they buy and so can't also be the requirement. That makes upgrade chains possible: upgrade B can only be bought after upgrade A.

* No option flag is needed; the field alone is enough.
* A player upgrade (`Type = PLAYER`) counts once the player has completed it. An object upgrade (`Type = OBJECT`) counts once the object the button belongs to has it, for example the building that researches the next upgrade.
* Until then the button is shown but disabled, like a button with `Options = NEED_UPGRADE`.
* On the special power shortcut bar, a button whose required player upgrade is missing is not shown (as with `NEED_UPGRADE`).
* The skirmish AI only queues an upgrade at a building whose button has its `RequiredUpgrade`, and the script condition that asks whether a command button is ready is false until it is met.

Example: the second upgrade can only be bought once the first is done.
```ini
CommandButton Command_UpgradeArmorTier2
  Command          = PLAYER_UPGRADE
  Upgrade          = Upgrade_ArmorTier2
  RequiredUpgrade  = Upgrade_ArmorTier1
  TextLabel        = CONTROLBAR:UpgradeArmorTier2
  DescriptLabel    = CONTROLBAR:ToolTipUpgradeArmorTier2
  ButtonImage      = SAArmorTier2
  ButtonBorderType = UPGRADE
End
```

### Tooltip

While an upgrade requirement is missing, the button's tooltip ends with a line `Requires: <upgrade>` (the `CONTROLBAR:Requirements` text, the same line buildings use for missing prerequisites). The upgrade's name is its `DisplayName` label, or the upgrade's INI name when it has none. The line is gone once the requirement is met.

This covers both `RequiredUpgrade` and the older form, `Upgrade = X` with `Options = NEED_UPGRADE` on a button that doesn't buy the upgrade (for example a special power that needs an upgrade). When a button also lacks a General's promotion or a building prerequisite, everything is listed in one `Requires:` line.

## CHECK_LIKE on Upgrade Buttons

`Options = CHECK_LIKE` makes a button show as checked (pushed in, with the `Cameo_push` overlay) while its command is the active one. The stock game uses it on `SWITCH_WEAPON` buttons, where the button for the weapon in use is checked. It also works for battle plans, the drawbridge toggle and overcharge.

On `PLAYER_UPGRADE` and `OBJECT_UPGRADE` buttons the option now marks an upgrade that has already been bought: once the upgrade is complete, the button is drawn in full color with the checked overlay, instead of the darkened look a bought upgrade normally gets.

* A player upgrade counts once the player has completed it, an object upgrade once the button's object has it.
* An object upgrade also counts while an upgrade module it triggers is still in effect, even if that module took the upgrade away again with `RemovesUpgrades`. This is how weapon switches built from two `WeaponSetUpgrade` modules work (each `TriggeredBy` its own upgrade and removing both): the button of the weapon set in use is checked, the other one is not. Buying the other upgrade resets the first module, so the check moves over.
* While the upgrade is still in production the button keeps the normal darkened, disabled look; it turns checked when the upgrade finishes.
* The button stays disabled: clicking it does nothing. Its tooltip shows the `PurchasedLabel` text while the object or player has the upgrade, and the normal `DescriptLabel` once a module has removed it again.
* It stays checked even while the button would otherwise be disabled for another reason (the building is unpowered, its production queue is full, ...).
* With several objects selected, an object upgrade button is checked only when every selected object that has the button already has the upgrade.
* Upgrade buttons without `CHECK_LIKE` look exactly as before.

Example:
```ini
CommandButton Command_UpgradeAmericaRangerFlashBangGrenade
  Command          = PLAYER_UPGRADE
  Upgrade          = Upgrade_AmericaRangerFlashBangGrenade
  Options          = CHECK_LIKE
  TextLabel        = CONTROLBAR:UpgradeAmericaFlashBangGrenade
  ButtonImage      = SSFlashbang
  ButtonBorderType = UPGRADE
  DescriptLabel    = CONTROLBAR:TooltipUSAUpgradeFlashBangGrenades
  PurchasedLabel   = CONTROLBAR:TooltipUSAUpgradeFlashBangGrenades
End
```

## Multi-Target Special Powers

CommandButton parameters were added to aim a special power at multiple target points in one activation (`NumberOfTargets`, anchor/target radii, markers, ...). See [Multi-Target Special Powers](/GeneralsGameCode_Modding/ini/special-power/#multi-target-special-powers).

## Sidebar Button Capacity

A `CommandSet` (sidebar) can now hold up to **32** command buttons (`MAX_COMMANDS_PER_SET`), up from the vanilla limit of 18. Slots are numbered `1` to `32`. How many are visible depends on the control bar layout (vanilla shows 14).
