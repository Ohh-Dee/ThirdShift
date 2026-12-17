// Third Shift

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "RepairPanel.h"
#include "RoomVariant.h"
#include "ShiftRoom.h"
#include "TestWorld.h"

/** An actor needs a root component before it can have a position. */
static AActor* MakeActorAt(FTestWorld& World, const FVector& Location)
{
	AActor* Actor = World.Spawn<AActor>();
	USceneComponent* Root = NewObject<USceneComponent>(Actor);
	Actor->SetRootComponent(Root);
	Root->RegisterComponent();
	Actor->SetActorLocation(Location);
	return Actor;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRepairPanelTest, "ThirdShift.Panel.Repair", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FRepairPanelTest::RunTest(const FString&)
{
	FTestWorld World;
	ARepairPanel* Panel = World.Spawn<ARepairPanel>();
	UPointLightComponent* Light = NewObject<UPointLightComponent>(Panel);
	Panel->SetRootComponent(Light);
	Light->RegisterComponent();
	AActor* Guard = MakeActorAt(World, FVector(100, 0, 0));

	AShiftRoom* Room = World.Spawn<AShiftRoom>();
	Room->Variants = { World.Spawn<ARoomVariant>(), World.Spawn<ARoomVariant>() };
	Panel->ShiftRoomToTrigger = Room;
	const float Full = Light->Intensity;
	World.BeginPlay();

	TestFalse(TEXT("A working panel cannot be used"), ISecurityInteractable::Execute_CanInteract(Panel, Guard));
	TestTrue(TEXT("Green when working"), Light->GetLightColor().G > Light->GetLightColor().R);

	Panel->BreakPanel();
	TestTrue(TEXT("Red when broken"), Light->GetLightColor().R > Light->GetLightColor().G);

	ISecurityInteractable::Execute_Interact(Panel, Guard);
	World.Advance(1.5f);
	ISecurityInteractable::Execute_StopInteract(Panel, Guard);
	const float Kept = Panel->RepairProgress;
	World.Advance(1.f);
	TestTrue(TEXT("About half done"), Panel->GetRepairFraction() > 0.4f && Panel->GetRepairFraction() < 0.6f);
	TestEqual(TEXT("Progress is kept after letting go"), Panel->RepairProgress, Kept);

	ISecurityInteractable::Execute_Interact(Panel, Guard);
	World.Advance(0.2f);
	Guard->SetActorLocation(FVector(400, 0, 0));
	World.Advance(0.2f);
	TestFalse(TEXT("Walking away stops the repair"), Panel->bIsRepairing);
	TestTrue(TEXT("Still broken"), Panel->bIsBroken);
	TestEqual(TEXT("The room has not changed yet"), Room->CurrentVariantIndex, 0);

	Guard->SetActorLocation(FVector(100, 0, 0));
	ISecurityInteractable::Execute_Interact(Panel, Guard);
	World.Advance(2.f);
	TestFalse(TEXT("Repaired"), Panel->bIsBroken);
	TestEqual(TEXT("The lamp stopped flickering"), Light->Intensity, Full);
	TestFalse(TEXT("Stops by itself when finished"), Panel->bIsRepairing);
	TestEqual(TEXT("Finishing the repair changes the room"), Room->CurrentVariantIndex, 1);
	return true;
}

#endif
