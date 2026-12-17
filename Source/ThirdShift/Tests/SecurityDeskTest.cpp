// Third Shift

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "GameFramework/DefaultPawn.h"
#include "GameFramework/PlayerController.h"
#include "SecurityCamera.h"
#include "SecurityDesk.h"
#include "ShiftManager.h"
#include "TestWorld.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSecurityDeskTest, "ThirdShift.Desk.Cameras", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FSecurityDeskTest::RunTest(const FString&)
{
	FTestWorld World;
	AShiftManager* Manager = World.Spawn<AShiftManager>();
	ASecurityDesk* Desk = World.Spawn<ASecurityDesk>();
	for (int32 i = 0; i < 3; ++i)
	{
		Desk->Cameras.Add(World.Spawn<ASecurityCamera>());
	}
	APlayerController* Controller = World.Spawn<APlayerController>();
	Controller->SetAsLocalPlayerController(); // No real player sits behind this one, so say it is ours.
	APawn* Guard = World.Spawn<ADefaultPawn>();
	World.BeginPlay();
	Controller->Possess(Guard);

	ISecurityInteractable::Execute_Interact(Desk, Guard);
	TestTrue(TEXT("Sitting down"), Desk->IsViewedBy(Guard));
	TestTrue(TEXT("Cameras cost power"), Manager->bCamerasInUse);
	TestTrue(TEXT("Cannot walk while watching"), Controller->IsMoveInputIgnored());

	Desk->PreviousCamera();
	TestEqual(TEXT("Going back from the first wraps to the last"), Desk->CurrentCameraIndex, 2);
	Desk->NextCamera();
	Desk->NextCamera();
	TestEqual(TEXT("And forward again"), Desk->CurrentCameraIndex, 1);
	World.Advance(0.5f);
	TestTrue(TEXT("Looking through that camera"), Controller->GetViewTarget() == Desk->Cameras[1]);

	ISecurityInteractable::Execute_Interact(Desk, Guard);
	World.Advance(0.5f);
	TestFalse(TEXT("Standing up"), Desk->bIsViewing);
	TestFalse(TEXT("Cameras are off"), Manager->bCamerasInUse);
	TestFalse(TEXT("Can walk again"), Controller->IsMoveInputIgnored());
	TestTrue(TEXT("Own view is back"), Controller->GetViewTarget() == Guard);

	ISecurityInteractable::Execute_Interact(Desk, Guard);
	Manager->Power = 0.01f;
	World.Advance(0.5f);
	TestFalse(TEXT("A blackout kicks the player off the desk"), Desk->bIsViewing);
	TestFalse(TEXT("And gives control back"), Controller->IsMoveInputIgnored());
	TestFalse(TEXT("The desk is dead without power"), ISecurityInteractable::Execute_CanInteract(Desk, Guard));
	return true;
}

#endif
