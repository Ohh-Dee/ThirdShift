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
