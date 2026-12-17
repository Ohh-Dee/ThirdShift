// Third Shift

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "RoomVariant.h"
#include "ShiftRoom.h"
#include "TestWorld.h"

static AShiftRoom* MakeRoom(FTestWorld& World, int32 NumVariants)
{
	AShiftRoom* Room = World.Spawn<AShiftRoom>();
	for (int32 i = 0; i < NumVariants; ++i)
	{
		Room->Variants.Add(World.Spawn<ARoomVariant>());
	}
	return Room;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShiftRoomTest, "ThirdShift.Room.Shift", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FShiftRoomTest::RunTest(const FString&)
{
	FTestWorld World;
	AShiftRoom* Room = MakeRoom(World, 4);
	Room->InitializeSeed(1234);
	World.BeginPlay();
	TestEqual(TEXT("Starts on variant 0"), Room->CurrentVariantIndex, 0);

	TArray<int32> Order;
	TSet<int32> Seen;
	for (int32 Shift = 0; Shift < 60; ++Shift)
	{
		const int32 Before = Room->CurrentVariantIndex;
		Room->ShiftToRandom();
		TestNotEqual(TEXT("A shift always changes the room"), Room->CurrentVariantIndex, Before);
		Order.Add(Room->CurrentVariantIndex);
		Seen.Add(Room->CurrentVariantIndex);

		for (int32 i = 0; i < Room->Variants.Num(); ++i)
		{
			const bool bShouldBeActive = i == Room->CurrentVariantIndex;
			TestEqual(TEXT("Only the current variant is visible"), !Room->Variants[i]->IsHidden(), bShouldBeActive);
			TestEqual(TEXT("Only the current variant is solid"), Room->Variants[i]->GetActorEnableCollision(), bShouldBeActive);
		}
	}
	TestEqual(TEXT("Every variant comes up"), Seen.Num(), 4);

	// The same seed must replay the same night.
	Room->ShowVariant(0);
	Room->InitializeSeed(1234);
	for (const int32 Expected : Order)
	{
		Room->ShiftToRandom();
		TestEqual(TEXT("Same seed, same order"), Room->CurrentVariantIndex, Expected);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShiftRoomEdgeTest, "ThirdShift.Room.TooFewVariants", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FShiftRoomEdgeTest::RunTest(const FString&)
{
	FTestWorld World;
	AShiftRoom* Empty = MakeRoom(World, 0);
	AShiftRoom* Single = MakeRoom(World, 1);
	World.BeginPlay();
	Empty->ShiftToRandom();
	Single->ShiftToRandom();
	TestEqual(TEXT("One variant stays put"), Single->CurrentVariantIndex, 0);
	TestFalse(TEXT("One variant stays visible"), Single->Variants[0]->IsHidden());
	return true;
}

#endif
