"""Prints the size of pack models we may use, so the level scripts can place them. Reads only, changes nothing."""
import unreal
names = """SM_Barrel_02 SM_Bottle_01 SM_Plastic_Crate02 SM_WoodCrate_01 SM_WoodCrate_02 SM_Tyres_01 SM_SteelPipe_01 SM_SteelPipe_02
SM_ElectricalPanel_01 SM_ElectricWire_02 SM_ElectricWire_03 SM_Air_Vents_02 SM_Air_Vents_04 SM_Wearhouse_Transpallet_01 SM_Wearhouse_Shelf_01
SM_Wearhouse_Shelf_02 SM_WoodenCableDrum_02 SM_WoodPlake01 SM_WoodPlake02 SM_WaterTank SM_Industrial_PumpMotorSkid_01 SM_FluorescentLight_01
SM_FluorescentLight_02 SM_IvyDecal_01 SM_Ivy_01 SM_DieselGenerator_01 SM_ElectricBox_02 SM_CardBox_01 SM_Cone""".split()
bucket = """SM_File_A SM_File_B SM_File_C SM_Drawer SM_Drawer_A SM_Chair SM_Chair_01 SM_ArmChair SM_Bookshelf SM_MetalFrameShelf SM_HandDryer SM_Kettle_A
SM_Kettle_B SM_MokaPot SM_CoffeeGrinder SM_ClassicConsole SM_WirelessHeadset_A SM_ModernCeilingLamp SM_HandDrill_A SM_HandSaw SM_ShoppingCart
SM_Canteen SM_Phonograph SM_GrandfatherClock_Body SM_Piano_A SM_VictorianSofa SM_OrnateMirror SM_Present_A SM_Trunk_Closed SM_Chest SM_Revolver
SM_Globe_SM_Globe SM_VintageGlobe SM_Nightstand_01 SM_Vinyl SM_DiningChair SM_GamingChair_01 SM_AntiqueVase SM_Anvil SM_Chisel_A""".split()
reg = unreal.AssetRegistryHelpers.get_asset_registry()
def find(root, name):
    for data in reg.get_assets_by_path(root, recursive=True):
        if str(data.asset_name) == name and str(data.asset_class_path.asset_name) == "StaticMesh":
            return str(data.package_name)
for root, group in (("/Game/OvergrownFactoryENV", names), ("/Game/UnrealBucket", bucket)):
    for name in group:
        path = find(root, name)
        if not path:
            unreal.log("SCAN %s missing" % name); continue
        mesh = unreal.load_asset(path)
        box = mesh.get_bounding_box()
        size = box.max - box.min
        unreal.log("SCAN %s %s size %.0f x %.0f x %.0f  min z %.0f  tris %d  nanite %s" % (name, path, size.x, size.y, size.z, box.min.z,
                   mesh.get_num_triangles(0), mesh.get_editor_property("nanite_settings").enabled))
