# SPDX-License-Identifier: GPL-3.0-or-later

import bpy
from bpy.props import BoolProperty, StringProperty
from bpy.types import Operator

from . import transfer


def get_context_action(context):
    act = getattr(context, "active_action", None)
    if act is not None:
        return act
    obj = context.active_object
    if obj and obj.animation_data and obj.animation_data.action:
        return obj.animation_data.action
    return None


def get_selected_slot(context, action):
    if action is None or len(action.slots) == 0:
        return None
    idx = context.window_manager.slotflow_active_slot_index
    if 0 <= idx < len(action.slots):
        return action.slots[idx]
    return action.slots.active or action.slots[0]


class ACTION_OT_slotflow_merge(Operator):
    bl_idname = "action.slotflow_merge"
    bl_label = "Merge to Slotted Action"
    bl_description = "Combine separate Actions from selected objects into one multi-slot Action"
    bl_options = {"REGISTER", "UNDO"}

    action_name: StringProperty(
        name="Action Name",
        default="MergedAction",
    )
    include_data: BoolProperty(
        name="Include Object Data (Camera / Light / Mesh)",
        default=True,
    )
    include_shapekeys: BoolProperty(
        name="Include Shape Keys",
        default=True,
    )
    include_materials: BoolProperty(
        name="Include Material Node Trees",
        default=False,
    )
    keep_originals: BoolProperty(
        name="Keep Original Actions",
        description="Retain source Actions instead of removing unreferenced single-slot originals",
        default=True,
    )

    @classmethod
    def poll(cls, context):
        return bool(context.selected_objects) and transfer.has_mergeable_targets(context.selected_objects)

    def invoke(self, context, event):
        if context.active_object:
            self.action_name = f"{context.active_object.name}_Combined"
        # Auto-enable materials if selected objects only reach 2+ targets when materials are included.
        base = transfer.collect_animated_targets(
            context.selected_objects,
            include_data=self.include_data,
            include_shapekeys=self.include_shapekeys,
            include_materials=False,
        )
        if len(base) < 2:
            self.include_materials = True
        return context.window_manager.invoke_props_dialog(self, width=340)

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "action_name")
        col = layout.column(align=True)
        col.prop(self, "include_data")
        col.prop(self, "include_shapekeys")
        col.prop(self, "include_materials")
        layout.prop(self, "keep_originals")

        n = len(
            transfer.collect_animated_targets(
                context.selected_objects,
                include_data=self.include_data,
                include_shapekeys=self.include_shapekeys,
                include_materials=self.include_materials,
            )
        )
        layout.label(
            text=f"Found {n} animated datablock(s) to merge",
            icon="INFO" if n >= 2 else "ERROR",
        )

    def execute(self, context):
        targets = transfer.collect_animated_targets(
            context.selected_objects,
            include_data=self.include_data,
            include_shapekeys=self.include_shapekeys,
            include_materials=self.include_materials,
        )
        if len(targets) < 2:
            self.report({"WARNING"}, "Select objects with at least two animated datablocks")
            return {"CANCELLED"}

        merged, count = transfer.merge_targets_to_action(
            targets,
            self.action_name.strip() or "MergedAction",
            keep_originals=self.keep_originals,
        )
        if len(merged.slots) > 0:
            merged.slots.active = merged.slots[0]
        context.window_manager.slotflow_active_slot_index = 0
        self.report({"INFO"}, f"Merged {count} slots into '{merged.name}'")
        return {"FINISHED"}


class ACTION_OT_slotflow_unpack(Operator):
    bl_idname = "action.slotflow_unpack"
    bl_label = "Unpack Slots to Actions"
    bl_description = "Split slots of the active Slotted Action into standalone single-slot Actions"
    bl_options = {"REGISTER", "UNDO"}

    active_slot_only: BoolProperty(
        name="Active Slot Only",
        description="Unpack only the selected slot instead of every slot in the Action",
        default=False,
    )
    rebind_users: BoolProperty(
        name="Rebind Assigned Datablocks",
        description="Point datablocks using each slot to its newly unpacked Action",
        default=True,
    )

    @classmethod
    def poll(cls, context):
        act = get_context_action(context)
        return act is not None and len(act.slots) >= 2

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=320)

    def execute(self, context):
        act = get_context_action(context)
        if act is None or len(act.slots) == 0:
            return {"CANCELLED"}

        if self.active_slot_only:
            slot = get_selected_slot(context, act)
            slots = [slot] if slot else []
        else:
            slots = list(act.slots)

        if not slots:
            return {"CANCELLED"}

        created = transfer.unpack_action_slots(act, slots, rebind_users=self.rebind_users)
        self.report({"INFO"}, f"Unpacked {len(created)} standalone Action(s)")
        return {"FINISHED"}


class ACTION_OT_slotflow_autobind(Operator):
    bl_idname = "action.slotflow_autobind"
    bl_label = "Auto-Bind Slots by Name"
    bl_description = "Match slots in the active Action to selected scene objects and datablocks by name"
    bl_options = {"REGISTER", "UNDO"}

    include_data: BoolProperty(name="Include Object Data", default=True)
    include_shapekeys: BoolProperty(name="Include Shape Keys", default=True)
    include_materials: BoolProperty(name="Include Materials", default=False)
    overwrite_existing: BoolProperty(
        name="Overwrite Existing Actions",
        description="Reassign datablocks even if they already have another Action assigned",
        default=False,
    )

    @classmethod
    def poll(cls, context):
        act = get_context_action(context)
        return act is not None and len(act.slots) > 0 and len(context.selected_objects) > 0

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=320)

    def execute(self, context):
        act = get_context_action(context)
        if act is None:
            return {"CANCELLED"}
        bound = transfer.autobind_action_to_objects(
            act,
            context.selected_objects,
            include_data=self.include_data,
            include_shapekeys=self.include_shapekeys,
            include_materials=self.include_materials,
            overwrite_existing=self.overwrite_existing,
        )
        self.report({"INFO"}, f"Bound {bound} slot(s) from '{act.name}'")
        return {"FINISHED"}


class ACTION_OT_slotflow_bind_active(Operator):
    bl_idname = "action.slotflow_bind_active"
    bl_label = "Bind Active Object to Slot"
    bl_description = "Assign the active Action and selected Slot to the active object (or its matching data/shape key)"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        act = get_context_action(context)
        return act is not None and get_selected_slot(context, act) is not None and context.active_object is not None

    def execute(self, context):
        act = get_context_action(context)
        slot = get_selected_slot(context, act)
        obj = context.active_object
        if act is None or slot is None or obj is None:
            return {"CANCELLED"}

        target_db = None
        for db, id_type, _ in transfer.iter_object_datablocks(
            [obj], include_data=True, include_shapekeys=True, include_materials=True
        ):
            if id_type == slot.target_id_type:
                target_db = db
                break

        if target_db is None:
            self.report({"WARNING"}, f"Active object has no {slot.target_id_type} datablock for slot '{slot.name_display}'")
            return {"CANCELLED"}

        ad = target_db.animation_data or target_db.animation_data_create()
        ad.action = act
        ad.action_slot = slot
        self.report({"INFO"}, f"Bound '{target_db.name}' to slot '{slot.name_display}'")
        return {"FINISHED"}


class ACTION_OT_slotflow_select_users(Operator):
    bl_idname = "action.slotflow_select_users"
    bl_label = "Select Bound Objects"
    bl_description = "Select all scene objects bound to the selected Action Slot"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        act = get_context_action(context)
        slot = get_selected_slot(context, act)
        return slot is not None and len(slot.users()) > 0

    def execute(self, context):
        act = get_context_action(context)
        slot = get_selected_slot(context, act)
        objs = transfer.resolve_slot_owner_objects(context.scene, slot)
        if not objs:
            self.report({"WARNING"}, "Bound datablocks are not linked in the current scene")
            return {"CANCELLED"}

        for o in context.view_layer.objects:
            o.select_set(False)
        for o in objs:
            if o.name in context.view_layer.objects:
                o.select_set(True)
        context.view_layer.objects.active = objs[0]
        self.report({"INFO"}, f"Selected {len(objs)} object(s) using '{slot.name_display}'")
        return {"FINISHED"}


class ACTION_OT_slotflow_duplicate_slot(Operator):
    bl_idname = "action.slotflow_duplicate_slot"
    bl_label = "Duplicate Slot"
    bl_description = "Duplicate the selected Action Slot along with its F-Curves and modifiers"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        act = get_context_action(context)
        return act is not None and act.is_editable and get_selected_slot(context, act) is not None

    def execute(self, context):
        act = get_context_action(context)
        slot = get_selected_slot(context, act)
        dup = transfer.duplicate_slot_with_curves(act, slot)
        act.slots.active = dup
        context.window_manager.slotflow_active_slot_index = len(act.slots) - 1
        self.report({"INFO"}, f"Duplicated slot '{dup.name_display}'")
        return {"FINISHED"}


class ACTION_OT_slotflow_remove_slot(Operator):
    bl_idname = "action.slotflow_remove_slot"
    bl_label = "Remove Slot"
    bl_description = "Remove the selected Action Slot from the active Action"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        act = get_context_action(context)
        return act is not None and act.is_editable and get_selected_slot(context, act) is not None

    def execute(self, context):
        act = get_context_action(context)
        slot = get_selected_slot(context, act)
        name = slot.name_display
        act.slots.remove(slot)
        wm = context.window_manager
        wm.slotflow_active_slot_index = min(wm.slotflow_active_slot_index, max(0, len(act.slots) - 1))
        self.report({"INFO"}, f"Removed slot '{name}'")
        return {"FINISHED"}


class ACTION_OT_slotflow_purge_unused(Operator):
    bl_idname = "action.slotflow_purge_unused"
    bl_label = "Purge Unbound Slots"
    bl_description = "Remove all slots in the active Action that have zero assigned users"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        act = get_context_action(context)
        if act is None or not act.is_editable or len(act.slots) == 0:
            return False
        return any(len(s.users()) == 0 for s in act.slots)

    def execute(self, context):
        act = get_context_action(context)
        unused = [s for s in act.slots if len(s.users()) == 0]
        for s in unused:
            act.slots.remove(s)
        wm = context.window_manager
        wm.slotflow_active_slot_index = min(wm.slotflow_active_slot_index, max(0, len(act.slots) - 1))
        self.report({"INFO"}, f"Purged {len(unused)} unbound slot(s)")
        return {"FINISHED"}


CLASSES = (
    ACTION_OT_slotflow_merge,
    ACTION_OT_slotflow_unpack,
    ACTION_OT_slotflow_autobind,
    ACTION_OT_slotflow_bind_active,
    ACTION_OT_slotflow_select_users,
    ACTION_OT_slotflow_duplicate_slot,
    ACTION_OT_slotflow_remove_slot,
    ACTION_OT_slotflow_purge_unused,
)
