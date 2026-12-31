# SPDX-License-Identifier: GPL-3.0-or-later

if "bpy" in locals():
    import importlib

    importlib.reload(transfer)
    importlib.reload(ops)
    importlib.reload(ui)
else:
    from . import ops, transfer, ui

import bpy
from bpy.props import IntProperty


def _on_slot_index_update(self, context):
    act = ops.get_context_action(context)
    if act is None:
        return
    idx = self.slotflow_active_slot_index
    if 0 <= idx < len(act.slots):
        act.slots.active = act.slots[idx]


CLASSES = (*ops.CLASSES, *ui.CLASSES)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.WindowManager.slotflow_active_slot_index = IntProperty(
        name="Active Slot",
        default=0,
        min=0,
        update=_on_slot_index_update,
    )
    bpy.types.DOPESHEET_MT_action.append(ui.draw_action_menu)


def unregister():
    bpy.types.DOPESHEET_MT_action.remove(ui.draw_action_menu)
    del bpy.types.WindowManager.slotflow_active_slot_index
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
