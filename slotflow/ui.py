# SPDX-License-Identifier: GPL-3.0-or-later

import bpy
from bpy.types import Menu, Panel, UIList

from . import ops, transfer


def _slot_type_label(slot):
    enum_items = slot.bl_rna.properties["target_id_type"].enum_items
    item = enum_items.get(slot.target_id_type)
    return item.name if item is not None else slot.target_id_type


class ACTION_UL_slotflow_slots(UIList):
    bl_idname = "ACTION_UL_slotflow_slots"

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        slot = item
        act = data
        if self.layout_type in {"DEFAULT", "COMPACT"}:
            split = layout.split(factor=0.66, align=True)
            split.prop(slot, "name_display", text="", emboss=False, icon_value=slot.target_id_type_icon)

            fc_count = transfer.slot_fcurve_count(act, slot)
            n_users = len(slot.users())

            sub = split.row(align=True)
            sub.alignment = "RIGHT"
            sub.label(text=f"{fc_count}fc")
            sub.label(text=str(n_users), icon="LINKED" if n_users > 0 else "UNLINKED")
        elif self.layout_type == "GRID":
            layout.alignment = "CENTER"
            layout.label(text="", icon_value=slot.target_id_type_icon)


class DOPESHEET_PT_slotflow(Panel):
    bl_label = "SlotFlow"
    bl_idname = "DOPESHEET_PT_slotflow"
    bl_space_type = "DOPESHEET_EDITOR"
    bl_region_type = "UI"
    bl_category = "Action"

    @classmethod
    def poll(cls, context):
        space = context.space_data
        return space is not None and space.mode in {"ACTION", "DOPESHEET"}

    def draw(self, context):
        layout = self.layout
        wm = context.window_manager
        act = ops.get_context_action(context)

        if act is None:
            col = layout.column(align=True)
            col.label(text="No active Action", icon="INFO")
            col.separator()
            col.operator("action.slotflow_merge", icon="AUTOMERGE_ON")
            return

        if not act.is_editable:
            layout.label(text="Linked Action (read-only)", icon="LIBRARY_DATA_DIRECT")

        row = layout.row()
        row.template_list(
            "ACTION_UL_slotflow_slots",
            "",
            act,
            "slots",
            wm,
            "slotflow_active_slot_index",
            rows=4,
        )

        col = row.column(align=True)
        col.operator("action.slotflow_duplicate_slot", icon="DUPLICATE", text="")
        col.operator("action.slotflow_remove_slot", icon="REMOVE", text="")
        col.separator()
        col.operator("action.slotflow_bind_active", icon="LINKED", text="")
        col.operator("action.slotflow_select_users", icon="RESTRICT_SELECT_OFF", text="")

        slot = ops.get_selected_slot(context, act)
        if slot is not None:
            box = layout.box()
            fc_count, f_start, f_end = transfer.slot_fcurve_summary(act, slot)
            users = slot.users()
            type_name = _slot_type_label(slot)

            info = box.column(align=True)
            if f_start is not None and f_end is not None:
                info.label(text=f"{type_name}  |  {fc_count} F-Curves ({int(f_start)}–{int(f_end)})")
            else:
                info.label(text=f"{type_name}  |  {fc_count} F-Curves")

            if users:
                names = ", ".join(u.name for u in users[:4])
                if len(users) > 4:
                    names += f" (+{len(users) - 4})"
                info.label(text=f"Users: {names}", icon="OBJECT_DATA")
            else:
                info.label(text="Unbound slot (no assigned users)", icon="UNLINKED")

        layout.separator(factor=0.5)
        ops_col = layout.column(align=True)
        ops_col.operator("action.slotflow_merge", icon="AUTOMERGE_ON")
        ops_col.operator("action.slotflow_unpack", icon="OUTLINER_OB_GROUP_INSTANCE")
        ops_col.operator("action.slotflow_autobind", icon="CON_ACTION")
        ops_col.operator("action.slotflow_purge_unused", icon="TRASH")


class DOPESHEET_MT_slotflow(Menu):
    bl_label = "SlotFlow"
    bl_idname = "DOPESHEET_MT_slotflow"

    def draw(self, context):
        layout = self.layout
        layout.operator("action.slotflow_merge", icon="AUTOMERGE_ON")
        layout.operator("action.slotflow_unpack", icon="OUTLINER_OB_GROUP_INSTANCE")
        layout.operator("action.slotflow_autobind", icon="CON_ACTION")
        layout.separator()
        layout.operator("action.slotflow_bind_active", icon="LINKED")
        layout.operator("action.slotflow_select_users", icon="RESTRICT_SELECT_OFF")
        layout.operator("action.slotflow_duplicate_slot", icon="DUPLICATE")
        layout.operator("action.slotflow_purge_unused", icon="TRASH")


def draw_action_menu(self, context):
    self.layout.separator()
    self.layout.menu("DOPESHEET_MT_slotflow", icon="ACTION_TWEAK")


CLASSES = (
    ACTION_UL_slotflow_slots,
    DOPESHEET_PT_slotflow,
    DOPESHEET_MT_slotflow,
)
