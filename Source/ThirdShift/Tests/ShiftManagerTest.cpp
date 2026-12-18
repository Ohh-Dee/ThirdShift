// Third Shift

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Components/PointLightComponent.h"
#include "Components/RectLightComponent.h"
#include "Engine/PointLight.h"
#include "RepairPanel.h"
#include "ShiftLight.h"
#include "ShiftManager.h"
#include "TestWorld.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShiftPowerTest, "ThirdShift.Shift.Power", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FShiftPowerTest::RunTest(const FString&)
{
	FTestWorld World;
	AShiftManager* Manager = World.Spawn<AShiftManager>();
	ARepairPanel* Panel = World.Spawn<ARepairPanel>();
	World.BeginPlay();

	TestEqual(TEXT("Found the panel by itself"), Manager->RepairPanels.Num(), 1);
	World.Advance(10.f);
	TestEqual(TEXT("10 seconds of base drain: super slow"), Manager->Power, 99.8f, 0.02f);

	Manager->bCamerasInUse = true;
	Panel->BreakPanel();
	TestEqual(TEXT("Cameras and a broken panel add up"), Manager->GetDrainRate(), 0.02f + 0.05f + 0.35f, 0.001f);

	Manager->Power = 0.1f;
	World.Advance(1.f);
	TestTrue(TEXT("Power out at zero"), Manager->bPowerOut);
	TestFalse(TEXT("A blackout does not end the shift"), Manager->bShiftOver);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShiftBlackoutTest, "ThirdShift.Shift.Blackout", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FShiftBlackoutTest::RunTest(const FString&)
{
	FTestWorld World;
	AShiftManager* Manager = World.Spawn<AShiftManager>();
	AShiftLight* Lamp = World.Spawn<AShiftLight>();
	Lamp->bFlickers = true;
	AShiftLight* Battery = World.Spawn<AShiftLight>();
	Battery->bEmergency = true;
	APointLight* Tagged = World.Spawn<APointLight>();
	Tagged->Tags.Add(TEXT("ShiftLight"));
	APointLight* Emergency = World.Spawn<APointLight>();
	World.BeginPlay();
	TestTrue(TEXT("The lamp is on"), Lamp->IsPowered());
	TestFalse(TEXT("The emergency lamp is off"), Battery->Light->IsVisible());

	Manager->Power = 0.f;
	World.Advance(0.2f);
	TestFalse(TEXT("The lamp has no power"), Lamp->IsPowered());
	TestTrue(TEXT("The emergency lamp comes on"), Battery->Light->IsVisible());
	World.Advance(12.f);
	TestFalse(TEXT("A broken lamp does not flicker back on"), Lamp->Light->IsVisible());
	TestFalse(TEXT("A normal light with the tag is off"), Tagged->GetLightComponent()->IsVisible());
	TestTrue(TEXT("A light without the tag stays on"), Emergency->GetLightComponent()->IsVisible());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShiftClockTest, "ThirdShift.Shift.ClockAndWin", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FShiftClockTest::RunTest(const FString&)
{
	FTestWorld World;
	AShiftManager* Manager = World.Spawn<AShiftManager>();
	World.BeginPlay();

	TestEqual(TEXT("Starts at midnight"), Manager->GetClockText().ToString(), FString(TEXT("12 AM")));
	World.Advance(81.f, 0.1f);
	TestEqual(TEXT("One hour is 80 seconds"), Manager->GetClockText().ToString(), FString(TEXT("1 AM")));
	TestFalse(TEXT("Not over yet"), Manager->bShiftOver);
	World.Advance(401.f, 0.1f);
	TestEqual(TEXT("Ends at 6 AM"), Manager->GetClockText().ToString(), FString(TEXT("6 AM")));
	TestTrue(TEXT("Shift is over"), Manager->bShiftOver);
	TestTrue(TEXT("Base drain alone leaves power"), Manager->Power > 20.f);
	return true;
}

/** Play a night and write down which panel broke when. */
static TArray<FString> RecordBreaks(int32 Seed)
{
	FTestWorld World;
	AShiftManager* Manager = World.Spawn<AShiftManager>();
	Manager->Seed = Seed;
	Manager->MaxPower = Manager->Power = 10000.f; // A blackout would stop the panels from breaking.
	for (int32 i = 0; i < 4; ++i)
	{
		FActorSpawnParameters Params;
		Params.Name = *FString::Printf(TEXT("Panel%d"), i);
		World->SpawnActor<ARepairPanel>(Params);
	}
	World.BeginPlay();

	TArray<FString> Breaks;
	int32 Broken = 0;
	for (int32 Second = 0; Second < 300; ++Second)
	{
		World.Advance(1.f, 0.25f);
		if (Manager->GetBrokenPanelCount() != Broken)
		{
			Broken = Manager->GetBrokenPanelCount();
			FString Line = FString::Printf(TEXT("%d:"), Second);
			for (const ARepairPanel* Panel : Manager->RepairPanels)
			{
				Line += Panel->bIsBroken ? TEXT("X") : TEXT("-");
			}
			Breaks.Add(Line);
		}
	}
	return Breaks;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShiftSeedTest, "ThirdShift.Shift.Seed", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FShiftSeedTest::RunTest(const FString&)
{
	const TArray<FString> First = RecordBreaks(77);
	const TArray<FString> Again = RecordBreaks(77);
	const TArray<FString> Other = RecordBreaks(78);
	TestEqual(TEXT("All four panels break within 300 seconds"), First.Num(), 4);
	TestTrue(TEXT("Same seed, same night"), First == Again);
	TestFalse(TEXT("Different seed, different night"), First == Other);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FNightsTest, "ThirdShift.ShiftManager.Nights", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FNightsTest::RunTest(const FString&)
{
	FTestWorld World;
	AShiftManager* First = World.Spawn<AShiftManager>();
	AShiftManager* Last = World.Spawn<AShiftManager>();
	First->ApplyNight(1);
	Last->ApplyNight(9);
	TestEqual(TEXT("Night 1 keeps the level's numbers"), First->BreakIntervalMin, 40.f);
	TestEqual(TEXT("There are 7 nights"), Last->Night, 7);
	TestTrue(TEXT("Night 7: breakers break about twice as often"), Last->BreakIntervalMin < 22.f && Last->BreakIntervalMax < 40.f);
	TestTrue(TEXT("Night 7: power drains faster"), Last->BaseDrain > First->BaseDrain * 1.3f);
	return true;
}

#endif
