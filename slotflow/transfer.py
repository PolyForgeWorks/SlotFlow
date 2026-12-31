# SPDX-License-Identifier: GPL-3.0-or-later

import re
import bpy
from bpy_extras import anim_utils

_SUFFIX_RE = re.compile(r"\.\d{3}$")


def iter_object_datablocks(
    objects,
    *,
    include_data=True,
    include_shapekeys=True,
    include_materials=False,
):
    seen = set()

    def _emit(db, owner):
        if db is None:
            return None
        ptr = db.as_pointer()
        if ptr in seen:
            return None
        seen.add(ptr)
        return (db, db.id_type, owner)

    for obj in objects:
        item = _emit(obj, obj)
        if item:
            yield item

        data = getattr(obj, "data", None)
        if data is None:
            continue

        if include_data:
            item = _emit(data, obj)
            if item:
                yield item

        if include_shapekeys:
            sk = getattr(data, "shape_keys", None)
            if sk is not None:
                item = _emit(sk, obj)
                if item:
                    yield item

        if include_materials and hasattr(data, "materials"):
            for mat in data.materials:
                if mat is None:
                    continue
                item = _emit(mat, obj)
                if item:
                    yield item
                nt = getattr(mat, "node_tree", None)
                if nt is not None:
                    item = _emit(nt, obj)
                    if item:
                        yield item


def has_mergeable_targets(objects):
    """Fast early-exit check for operator poll()."""
    found = 0
    for db, _, _ in iter_object_datablocks(
        objects,
        include_data=True,
        include_shapekeys=True,
        include_materials=True,
    ):
        ad = getattr(db, "animation_data", None)
        if ad is not None and ad.action is not None and ad.action_slot is not None:
            found += 1
            if found >= 2:
                return True
    return False


def collect_animated_targets(
    objects,
    *,
    include_data=True,
    include_shapekeys=True,
    include_materials=False,
):
    targets = []
    for db, id_type, owner in iter_object_datablocks(
        objects,
        include_data=include_data,
        include_shapekeys=include_shapekeys,
        include_materials=include_materials,
    ):
        ad = getattr(db, "animation_data", None)
        if ad is None or ad.action is None or ad.action_slot is None:
            continue
        targets.append((db, id_type, ad.action, ad.action_slot, owner))
    return targets


def _copy_fcurve_modifiers(src_fc, dst_fc):
    for src_mod in src_fc.modifiers:
        dst_mod = dst_fc.modifiers.new(type=src_mod.type)
        if src_mod.type == "GENERATOR":
            dst_mod.poly_order = src_mod.poly_order
        for prop in src_mod.bl_rna.properties:
            ident = prop.identifier
            if prop.is_readonly or prop.type == "COLLECTION" or ident in {"rna_type", "type", "coefficients"}:
                continue
            setattr(dst_mod, ident, getattr(src_mod, ident))

        if src_mod.type == "ENVELOPE":
            for pt in src_mod.control_points:
                npt = dst_mod.control_points.add(pt.frame)
                npt.min = pt.min
                npt.max = pt.max
        elif src_mod.type == "GENERATOR":
            for i, coeff in enumerate(src_mod.coefficients):
                if i < len(dst_mod.coefficients):
                    dst_mod.coefficients[i] = coeff


def copy_fcurve(src_fc, dst_cb):
    group_name = src_fc.group.name if src_fc.group else ""
    dst_fc = dst_cb.fcurves.find(src_fc.data_path, index=src_fc.array_index)
    if dst_fc is not None:
        dst_cb.fcurves.remove(dst_fc)

    dst_fc = dst_cb.fcurves.new(
        src_fc.data_path,
        index=src_fc.array_index,
        group_name=group_name,
    )
    dst_fc.extrapolation = src_fc.extrapolation
    dst_fc.color_mode = src_fc.color_mode
    if src_fc.color_mode == "CUSTOM":
        dst_fc.color = src_fc.color
    dst_fc.mute = src_fc.mute
    dst_fc.lock = src_fc.lock
    dst_fc.auto_smoothing = src_fc.auto_smoothing

    n_pts = len(src_fc.keyframe_points)
    if n_pts > 0:
        dst_fc.keyframe_points.add(n_pts)
        for src_kp, dst_kp in zip(src_fc.keyframe_points, dst_fc.keyframe_points):
            dst_kp.co = src_kp.co
            dst_kp.type = src_kp.type
            dst_kp.interpolation = src_kp.interpolation
            dst_kp.easing = src_kp.easing
            dst_kp.amplitude = src_kp.amplitude
            dst_kp.period = src_kp.period
            dst_kp.back = src_kp.back
            # Switch to FREE before writing handle coords so auto-handles do not overwrite them.
            dst_kp.handle_left_type = "FREE"
            dst_kp.handle_right_type = "FREE"
            dst_kp.handle_left = src_kp.handle_left
            dst_kp.handle_right = src_kp.handle_right
            dst_kp.handle_left_type = src_kp.handle_left_type
            dst_kp.handle_right_type = src_kp.handle_right_type

    _copy_fcurve_modifiers(src_fc, dst_fc)
    dst_fc.update()
    return dst_fc


def copy_channelbag(src_cb, dst_cb):
    if src_cb is None or dst_cb is None:
        return 0
    for src_fc in src_cb.fcurves:
        copy_fcurve(src_fc, dst_cb)
    return len(src_cb.fcurves)


def _unique_slot_name(action, id_type, base_name):
    existing = {s.name_display for s in action.slots if s.target_id_type == id_type}
    if base_name not in existing:
        return base_name
    i = 1
    while f"{base_name}.{i:03d}" in existing:
        i += 1
    return f"{base_name}.{i:03d}"


def merge_targets_to_action(targets, action_name, *, keep_originals=True):
    merged = bpy.data.actions.new(name=action_name)
    source_actions = set()

    for db, id_type, src_act, src_slot, owner in targets:
        source_actions.add(src_act)
        base_name = db.name if id_type == "OBJECT" else f"{owner.name}_{db.name}"
        slot_name = _unique_slot_name(merged, id_type, base_name)
        dst_slot = merged.slots.new(id_type=id_type, name=slot_name)

        src_cb = anim_utils.action_get_channelbag_for_slot(src_act, src_slot)
        dst_cb = anim_utils.action_ensure_channelbag_for_slot(merged, dst_slot)
        copy_channelbag(src_cb, dst_cb)

        db.animation_data.action = merged
        db.animation_data.action_slot = dst_slot

    if not keep_originals:
        for act in source_actions:
            if act != merged and act.users == 0:
                bpy.data.actions.remove(act)

    return merged, len(targets)


def unpack_action_slots(action, slots, *, rebind_users=True):
    created = []
    for slot in list(slots):
        new_act = bpy.data.actions.new(name=f"{action.name}_{slot.name_display}")
        new_act.use_frame_range = action.use_frame_range
        new_act.frame_start = action.frame_start
        new_act.frame_end = action.frame_end
        new_act.use_cyclic = action.use_cyclic

        new_slot = new_act.slots.new(id_type=slot.target_id_type, name=slot.name_display)
        src_cb = anim_utils.action_get_channelbag_for_slot(action, slot)
        dst_cb = anim_utils.action_ensure_channelbag_for_slot(new_act, new_slot)
        copy_channelbag(src_cb, dst_cb)

        if rebind_users:
            for user_id in list(slot.users()):
                ad = getattr(user_id, "animation_data", None)
                if ad is not None and ad.action == action and ad.action_slot == slot:
                    ad.action = new_act
                    ad.action_slot = new_slot

        created.append(new_act)
    return created


def duplicate_slot_with_curves(action, src_slot):
    new_name = _unique_slot_name(action, src_slot.target_id_type, src_slot.name_display)
    dst_slot = action.slots.new(id_type=src_slot.target_id_type, name=new_name)
    src_cb = anim_utils.action_get_channelbag_for_slot(action, src_slot)
    dst_cb = anim_utils.action_ensure_channelbag_for_slot(action, dst_slot)
    copy_channelbag(src_cb, dst_cb)
    return dst_slot


def _norm_name(name):
    return _SUFFIX_RE.sub("", name).strip().lower()


def autobind_action_to_objects(
    action,
    objects,
    *,
    include_data=True,
    include_shapekeys=True,
    include_materials=False,
    overwrite_existing=False,
):
    candidates = list(
        iter_object_datablocks(
            objects,
            include_data=include_data,
            include_shapekeys=include_shapekeys,
            include_materials=include_materials,
        )
    )

    bound = 0
    used_ptrs = set()

    for slot in action.slots:
        s_type = slot.target_id_type
        s_exact = slot.name_display
        s_norm = _norm_name(s_exact)

        match = None
        for db, id_type, owner in candidates:
            if id_type != s_type or db.as_pointer() in used_ptrs:
                continue
            if db.name == s_exact or f"{owner.name}_{db.name}" == s_exact:
                match = db
                break

        if match is None:
            for db, id_type, owner in candidates:
                if id_type != s_type or db.as_pointer() in used_ptrs:
                    continue
                norm_comp = f"{_norm_name(owner.name)}_{_norm_name(db.name)}"
                if _norm_name(db.name) == s_norm or norm_comp == s_norm:
                    match = db
                    break

        if match is None:
            continue

        ad = match.animation_data
        if ad is not None and ad.action is not None and ad.action != action and not overwrite_existing:
            continue
        if ad is None:
            ad = match.animation_data_create()

        ad.action = action
        ad.action_slot = slot
        used_ptrs.add(match.as_pointer())
        bound += 1

    return bound


def resolve_slot_owner_objects(scene, slot):
    user_ptrs = {u.as_pointer() for u in slot.users()}
    if not user_ptrs:
        return []

    matched = []
    for obj in scene.objects:
        if obj.as_pointer() in user_ptrs:
            matched.append(obj)
            continue
        data = getattr(obj, "data", None)
        if data is None:
            continue
        if data.as_pointer() in user_ptrs:
            matched.append(obj)
            continue
        sk = getattr(data, "shape_keys", None)
        if sk is not None and sk.as_pointer() in user_ptrs:
            matched.append(obj)
            continue
        if hasattr(data, "materials"):
            for mat in data.materials:
                if mat is None:
                    continue
                if mat.as_pointer() in user_ptrs:
                    matched.append(obj)
                    break
                nt = getattr(mat, "node_tree", None)
                if nt is not None and nt.as_pointer() in user_ptrs:
                    matched.append(obj)
                    break
    return matched


def slot_fcurve_count(action, slot):
    cb = anim_utils.action_get_channelbag_for_slot(action, slot)
    return 0 if cb is None else len(cb.fcurves)


def slot_fcurve_summary(action, slot):
    cb = anim_utils.action_get_channelbag_for_slot(action, slot)
    if cb is None or len(cb.fcurves) == 0:
        return (0, None, None)

    f_min = None
    f_max = None
    for fc in cb.fcurves:
        if len(fc.keyframe_points) == 0:
            continue
        start, end = fc.range()
        f_min = start if f_min is None else min(f_min, start)
        f_max = end if f_max is None else max(f_max, end)
    return (len(cb.fcurves), f_min, f_max)
