"""Shared helpers for our Unreal scripts. Everything here is safe to run again and again."""
import unreal

GENERATED = "/Game/ThirdShift/Generated"
INPUT = "/Game/ThirdShift/Input"          # Oscar's input assets live here too: load those, never change them.
assets = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def fail(message):
    raise RuntimeError("TS FAILED: " + message)


def load(path):
    asset = unreal.load_asset(path)
    if not asset:
        fail("missing asset " + path)
    return asset


def create(path, asset_class, factory):
    """Load the asset if our script made it before, otherwise create it."""
    if assets.does_asset_exist(path):
        return load(path)
    folder, name = path.rsplit("/", 1)
    asset = tools.create_asset(name, folder, asset_class, factory)
    if not asset:
        fail("could not create " + path)
    return asset


def blueprint(name, parent_class):
    """Create (or load) a Blueprint child of a C++ class in Generated/Blueprints. Returns (asset, defaults)."""
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", parent_class)
    bp = create(GENERATED + "/Blueprints/" + name, unreal.Blueprint, factory)
    return bp, defaults(bp)


def defaults(bp):
    """The object that holds a Blueprint's Class Defaults."""
    return unreal.get_default_object(bp.generated_class())


def set_all(target, **properties):
    for key, value in properties.items():
        target.set_editor_property(key, value)


def finish(bp):
    """Compile and save a Blueprint."""
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    save(bp)


def save(asset):
    if not assets.save_loaded_asset(asset, only_if_is_dirty=False):
        fail("could not save " + asset.get_path_name())
    unreal.log("SAVED " + asset.get_path_name())


# --- Components inside Blueprints ---

_subobjects = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
_subobject_tools = unreal.SubobjectDataBlueprintFunctionLibrary


def _object_of(handle):
    return _subobject_tools.get_object(_subobjects.k2_find_subobject_data_from_handle(handle))


def _our_components(bp):
    found = []
    for handle in _subobjects.k2_gather_subobject_data_for_blueprint(bp)[1:]:  # The first one is the actor itself.
        data = _subobjects.k2_find_subobject_data_from_handle(handle)
        if _subobject_tools.can_delete(data) and not _subobject_tools.is_default_scene_root(data):
            found.append(handle)
    return found


def clear_components(bp):
    """Remove the components a previous run added, so they are never added twice."""
    # One at a time, asking again after each: removing one changes the list.
    left = _our_components(bp)
    while left:
        actor = _subobjects.k2_gather_subobject_data_for_blueprint(bp)[0]
        _subobjects.delete_subobjects(actor, [left[-1]], bp)
        now = _our_components(bp)
        if len(now) >= len(left):
            fail("could not clear the components of " + bp.get_name())
        left = now


def add_component(bp, component_class, name, location=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1),
                  collision=None, **properties):
    """Add a component to a Blueprint. Rotation is (roll, pitch, yaw) in degrees; collision is a preset name."""
    root = _subobjects.k2_gather_subobject_data_for_blueprint(bp)[0]
    params = unreal.AddNewSubobjectParams(parent_handle=root, new_class=component_class, blueprint_context=bp)
    handle, reason = _subobjects.add_new_subobject(params)
    if not _subobject_tools.is_handle_valid(handle):
        fail("component %s: %s" % (name, reason))
    _subobjects.rename_subobject(handle, unreal.Text(name))
    component = _object_of(handle)
    set_all(
        component,
        relative_location=unreal.Vector(*location),
        relative_rotation=unreal.Rotator(roll=rotation[0], pitch=rotation[1], yaw=rotation[2]),
        relative_scale3d=unreal.Vector(*scale),
        **properties
    )
    if collision:
        component.set_collision_profile_name(collision)
    return component


CUBE = "/Engine/BasicShapes/Cube"  # 100 cm, with its pivot in the middle.


def add_box(bp, name, center, size, **properties):
    """A plain box. Center and size in cm."""
    return add_component(bp, unreal.StaticMeshComponent, name, center, scale=[s / 100.0 for s in size],
                         static_mesh=load(CUBE), **properties)


def add_mesh(bp, name, mesh, location=(0, 0, 0), yaw=0, roll=0, size=1.0, **properties):
    return add_component(bp, unreal.StaticMeshComponent, name, location, (roll, 0, yaw), (size, size, size), static_mesh=load(mesh), **properties)
