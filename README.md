# SlotFlow

Workflow tools for managing **Slotted Actions** and **Channelbags** in Blender 5.0+.

![SlotFlow Action Editor Sidebar](images/slotflow_ext_preview_1280x720.png)

## What It Does

Blender 5.0+ allows a single Action to animate multiple datablocks (Objects, Armatures, Shape Keys, Cameras, Lights, and Material Node Trees) through typed **Action Slots**. SlotFlow adds a compact panel to the **Dope Sheet / Action Editor** sidebar (`Action` tab) and the **Action** menu for common multi-slot tasks:

- **Merge to Slotted Action**: Combines separate Actions from selected objects (optionally including Object Data, Shape Keys, and Material Node Trees) into a single Slotted Action. Preserves Bezier handle coordinates and types, interpolation, easing, extrapolation, channel groups, and F-Curve modifiers (`CYCLES`, `NOISE`, `ENVELOPE`, `GENERATOR`, etc.).
- **Unpack Slots to Actions**: Splits all slots (or only the active slot) back into standalone single-slot Actions for game engines (FBX / glTF) or external pipelines, preserving manual frame ranges and optionally rebinding assigned datablocks.
- **Auto-Bind Slots by Name**: Matches slots in the active Action to selected scene objects and nested datablocks by ID type and name, handling `.001` numeric suffixes when appending or duplicating rigs and shots.
- **Slot List & Utilities**: View each slot's datablock type, F-Curve count, frame range, and assigned users; rename inline; duplicate a slot with its F-Curves and modifiers; bind the active object; select all scene objects bound to a slot; or purge unbound slots.

## Where to Find It

- **Dope Sheet / Action Editor -> Sidebar (`N`) -> `Action` tab -> `SlotFlow`**
- **Action Editor -> `Action` menu -> `SlotFlow`**

## Requirements

- Blender **5.0.0** or later (tested on Blender 5.3.0).
- Pure Python, no external dependencies, `GPL-3.0-or-later`.

## Installation

1. Download `slotflow-1.0.0.zip` from [Releases](https://github.com/PolyForgeWorks/SlotFlow/releases/latest).
2. In Blender: `Edit -> Preferences -> Get Extensions -> Install from Disk...`

## Bug Reports

Please report bugs or edge cases on [GitHub Issues](https://github.com/PolyForgeWorks/SlotFlow/issues) with your Blender version and steps to reproduce.
