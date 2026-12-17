// Third Shift

#include "ShiftRoom.h"
#include "GuardCharacter.h"
#include "Kismet/GameplayStatics.h"
#include "LostPlace.h"
#include "NavigationSystem.h"
#include "RoomVariant.h"
#include "ThirdShift.h"
#include "TimerManager.h"

AShiftRoom::AShiftRoom()
{
	PrimaryActorTick.bCanEverTick = false;
}

void AShiftRoom::BeginPlay()
{
	Super::BeginPlay();

	// The shift manager normally sets the seed. This keeps the room working in a level without one.
	if (!bSeeded)
	{
		Stream.GenerateNewSeed();
		bSeeded = true;
	}

	if (Variants.Num() > 0)
	{
		ShowVariant(CurrentVariantIndex);
	}
}

void AShiftRoom::InitializeSeed(int32 Seed)
{
	// Mix in this room's name. Otherwise two shift rooms would change in exactly the same order.
	Stream.Initialize(static_cast<int32>(HashCombine(GetTypeHash(Seed), GetTypeHash(GetName()))));
	bSeeded = true;
}

void AShiftRoom::ShowVariant(int32 Index)
{
	if (!Variants.IsValidIndex(Index))
	{
		UE_LOG(LogThirdShift, Warning, TEXT("%s: there is no variant %d (it has %d)."), *GetName(), Index, Variants.Num());
		return;
	}

	CurrentVariantIndex = Index;

	// Hide the old rooms first and show the new one last, so two sets of walls are never solid together.
	for (int32 i = 0; i < Variants.Num(); ++i)
	{
		if (i != Index && IsValid(Variants[i]))
		{
			Variants[i]->SetVariantActive(false);
		}
	}
	if (IsValid(Variants[Index]))
	{
		Variants[Index]->SetVariantActive(true);
	}

	RebuildNavigation();
	OnRoomShifted.Broadcast(Index);
}

void AShiftRoom::ShiftToRandom()
{
	if (Variants.Num() < 2)
	{
		return; // Nothing to change to.
	}

	// Pick from one number fewer than we have, then step over the current room.
	// That way every other room is equally likely, and the room always changes.
	int32 Next = Stream.RandRange(0, Variants.Num() - 2);
	if (Next >= CurrentVariantIndex)
	{
		++Next;
	}
	ShowVariant(Next);

	// The room itself may be placed anywhere. Its variants always stand in the right spot.
	if (IsValid(Variants[Next]))
	{
		UGameplayStatics::PlaySoundAtLocation(this, ShiftSound, Variants[Next]->GetActorLocation());
	}
	GetWorldTimerManager().SetTimer(DoorSoundTimer, this, &AShiftRoom::PlayDoorSound, DoorSoundDelay, false);
}

void AShiftRoom::ShiftAround(AGuardCharacter* Guard, const FTransform& Panel)
{
	if (Guard && LostPlaces.Num() > 0 && Stream.FRand() < LostChance)
	{
		if (ALostPlace* Place = LostPlaces[Stream.RandRange(0, LostPlaces.Num() - 1)])
		{
			// The lost place gets a copy of the room as it is now, so the player notices nothing yet.
			Place->Enter(Guard, Panel, Stream.RandRange(0, MAX_int32 - 1), Variants.IsValidIndex(CurrentVariantIndex) ? Variants[CurrentVariantIndex].Get() : nullptr);
		}
	}
	// The real room always changes, so it is also different when the player comes back.
	ShiftToRandom();
}

void AShiftRoom::PlayDoorSound()
{
	if (Variants.IsValidIndex(CurrentVariantIndex) && IsValid(Variants[CurrentVariantIndex]))
	{
		UGameplayStatics::PlaySoundAtLocation(this, DoorSound, Variants[CurrentVariantIndex]->GetActorLocation());
	}
}

void AShiftRoom::RebuildNavigation() const
{
	UNavigationSystemV1* NavSystem = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	if (!NavSystem)
	{
		return;
	}

	FBox RoomBounds(ForceInit);
	for (const ARoomVariant* Variant : Variants)
	{
		if (IsValid(Variant))
		{
			// "true" includes parts without collision, because the hidden rooms have theirs turned off.
			RoomBounds += Variant->GetComponentsBoundingBox(/*bNonColliding=*/true);
		}
	}

	// Only this room is rebuilt, not the whole level. This needs RuntimeGeneration=Dynamic,
	// which is set in Config/DefaultEngine.ini.
	if (RoomBounds.IsValid)
	{
		NavSystem->AddDirtyArea(RoomBounds, ENavigationDirtyFlag::All, TEXT("ShiftRoom"));
	}
}
