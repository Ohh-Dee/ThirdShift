// Third Shift

#include "SafeRoom.h"
#include "Components/BoxComponent.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "GuardCharacter.h"
#include "Kismet/GameplayStatics.h"
#include "SafeDoor.h"
#include "ShiftEnemy.h"
#include "ShiftEnemyController.h"
#include "ShiftManager.h"
#include "SuspicionComponent.h"

ASafeRoom::ASafeRoom()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.2f; // Five times per second is plenty.

	Area = CreateDefaultSubobject<UBoxComponent>(TEXT("Area"));
	SetRootComponent(Area);
	Area->SetBoxExtent(FVector(100.f));
	Area->SetCollisionEnabled(ECollisionEnabled::NoCollision); // Only used to measure, see Contains below.
	Area->SetCanEverAffectNavigation(false);
}

void ASafeRoom::BeginPlay()
{
	Super::BeginPlay();
	if (Doors.Num() == 0)
	{
		for (TActorIterator<ASafeDoor> It(GetWorld()); It; ++It)
		{
			Doors.Add(*It);
		}
	}
}

/** Is this actor's middle inside the box? */
static bool Contains(const UBoxComponent* Box, const AActor* Actor)
{
	const FVector Local = Box->GetComponentTransform().InverseTransformPosition(Actor->GetActorLocation());
	return FBox(-Box->GetUnscaledBoxExtent(), Box->GetUnscaledBoxExtent()).IsInside(Local);
}

bool ASafeRoom::IsLocked() const
{
	const AGuardCharacter* Guard = Cast<AGuardCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Guard || Guard->IsDead() || Doors.Num() == 0 || !Contains(Area, Guard))
	{
		return false;
	}
	for (const ASafeDoor* Door : Doors)
	{
		if (!IsValid(Door) || !Door->IsShut())
		{
			return false;
		}
	}
	for (TActorIterator<AShiftEnemy> It(GetWorld()); It; ++It)
	{
		if (!It->IsDead() && Contains(Area, *It))
		{
			return false; // Locked in together with one of them. Not safe at all.
		}
	}
	return true;
}

bool ASafeRoom::IsPlayerLockedIn(const UObject* WorldContextObject)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContextObject, EGetWorldErrorMode::ReturnNull) : nullptr;
	if (!World)
	{
		return false;
	}
	for (TActorIterator<ASafeRoom> It(World); It; ++It)
	{
		if (It->IsLocked())
		{
			return true;
		}
	}
	return false;
}

void ASafeRoom::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	LockedFor = IsLocked() ? LockedFor + DeltaTime : 0.f;
	const bool bNowSafe = LockedFor > 0.f && LockedFor >= CalmTime;
	if (bNowSafe)
	{
		CalmEnemies(); // Again and again, so a noise from inside does not start a new hunt.
	}
	if (bNowSafe != bSafe)
	{
		bSafe = bNowSafe;
		OnSafeChanged.Broadcast(bSafe);
	}
}

void ASafeRoom::CalmEnemies() const
{
	for (TActorIterator<AShiftEnemyController> It(GetWorld()); It; ++It)
	{
		It->Forget();
	}
	if (const AShiftManager* Manager = AShiftManager::GetShiftManager(this))
	{
		Manager->Suspicion->CalmDown();
	}
}
