# SlotFlow

Workflow utilities for managing **Slotted Actions** and **Channelbags** in Blender 5.0+.

![SlotFlow Action Editor Sidebar](images/slotflow_ext_preview_1280x720.png)

## What It Does

Blender 5.0+ allows a single Action to animate multiple datablocks (Objects, Armatures, Shape Keys, Cameras, Lights, and Material Node Trees) through typed **Action Slots**. SlotFlow adds a lightweight panel to the **Action Editor / Dope Sheet** sidebar (`Action` tab) and the **Action** menu to handle common multi-slot tasks cleanly:

- **Merge to Slotted Action**: Combines separate Actions from selected objects — optionally including Object Data (Camera, Light, Mesh), Shape Keys, and Material Node Trees — into one unified Slotted Action. Preserves Bezier handle coordinates and types, interpolation, easing, extrapolation, channel groups, and F-Curve modifiers (`CYCLES`, `NOISE`, `ENVELOPE`, `GENERATOR`, etc.).
- **Unpack Slots to Actions**: Splits all slots (or just the active slot) back into standalone single-slot Actions for game engines (FBX / glTF) or external pipelines, with optional automatic rebinding.
- **Auto-Bind Slots by Name**: Matches slots in the active Action to selected scene objects and nested datablocks by ID type and name (handling `.001` numeric suffixes when appending rigs or shots).
- **Slot Matrix & Utilities**: Inspect every slot's datablock type, F-Curve count, frame range, and assigned users; rename inline; duplicate a slot with all curves and modifiers; bind the active object; select all 3D Viewport objects bound to a slot; or purge unbound slots.

## Where to Find It

- **Dope Sheet / Action Editor → Sidebar (`N`) → `Action` tab → `SlotFlow`**
- **Action Editor → `Action` menu → `SlotFlow`**

## Requirements

- Blender **5.0.0** or later (tested on Blender 5.3.0).
- Pure Python, zero external dependencies, `GPL-3.0-or-later`.

## Installation

1. Download `slotflow-1.0.0.zip` from [Releases](https://github.com/PolyForgeWorks/SlotFlow/releases/latest).
2. In Blender: `Edit → Preferences → Get Extensions → Install from Disk...`

## Bug Reports

Please report issues or edge cases on the [GitHub Issues](https://github.com/PolyForgeWorks/SlotFlow/issues) page with your Blender version and steps to reproduce.
