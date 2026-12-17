// Third Shift

#include "LostPlace.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SceneComponent.h"
#include "EnemySpawner.h"
#include "ExitDoor.h"
#include "GuardCharacter.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "RoomVariant.h"
#include "ShiftEnemy.h"
#include "ShiftEnemyController.h"
#include "ShiftLight.h"
#include "ShiftManager.h"
#include "Supervisor.h"
#include "ThirdShift.h"
#include "TimerManager.h"

ALostPlace::ALostPlace()
{
	PrimaryActorTick.bCanEverTick = false;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

/** Move the guard and turn the view with the body. */
static void Put(AGuardCharacter* Guard, const FVector& Location, float BodyYaw, float ViewYaw)
{
	Guard->TeleportTo(Location, FRotator(0.f, BodyYaw, 0.f), false, true);
	if (AController* Controller = Guard->GetController())
	{
		FRotator View = Controller->GetControlRotation();
		View.Yaw = ViewYaw;
		Controller->SetControlRotation(View);
	}
}

void ALostPlace::Enter(AGuardCharacter* Guard, const FTransform& FromPanel, int32 Random, const ARoomVariant* Room)
{
	if (!Guard || Visitor || !ExitDoor || ExitSpots.Num() == 0 || !ReturnPoint)
	{
		UE_LOG(LogThirdShift, Warning, TEXT("%s is not ready: it needs an exit door, exit spots and a return point."), *GetName());
		return;
	}

	const AActor* Spot = ExitSpots[FMath::Abs(Random) % ExitSpots.Num()];
	ExitDoor->SetActorLocationAndRotation(Spot->GetActorLocation(), Spot->GetActorRotation());
	ExitDoor->Place = this;

	// Same distance, same side, same direction, but seen from our panel.
	const float Turn = GetActorRotation().Yaw - FromPanel.Rotator().Yaw;
	const FVector Location = GetActorTransform().TransformPositionNoScale(FromPanel.InverseTransformPositionNoScale(Guard->GetActorLocation()));
	Visitor = Guard;
	CopyRoom(Room, FromPanel); // Before the guard arrives, or they would fall.
	Put(Guard, Location, Guard->GetActorRotation().Yaw + Turn, Guard->GetControlRotation().Yaw + Turn);
	for (AEnemySpawner* Spawner : Spawners)
	{
		if (Spawner)
		{
			Spawner->SpawnEnemies(Spawner->MaxAlive);
			for (AShiftEnemy* Enemy : Spawner->GetAliveEnemies())
			{
				if (Enemy->ChaseSpeed < 100.f)
				{
					Enemy->Hurry(HurryFactor);
				}
			}
		}
	}
	GetWorldTimerManager().SetTimer(HuntTimer, this, &ALostPlace::Hunt, HuntInterval, true);
	GetWorldTimerManager().SetTimer(BossTimer, this, &ALostPlace::BringBoss, BossDelay, false);
	UE_LOG(LogThirdShift, Display, TEXT("Lost in %s"), *GetName());
}

void ALostPlace::CopyRoom(const ARoomVariant* Room, const FTransform& FromPanel)
{
	if (!Room)
	{
		return;
	}
	const FTransform There = Room->GetActorTransform().GetRelativeTransform(FromPanel) * GetActorTransform();
	RoomCopy = GetWorld()->SpawnActor<ARoomVariant>(Room->GetClass(), There);
	const AShiftManager* Manager = AShiftManager::GetShiftManager(this);
	if (RoomCopy && Manager && Manager->bPowerOut)
	{
		// New lamps are lit. In a blackout the real ones are not.
		TArray<AActor*> Lamps;
		RoomCopy->GetAttachedActors(Lamps);
		for (AActor* Lamp : Lamps)
		{
			if (AShiftLight* Light = Cast<AShiftLight>(Lamp))
			{
				Light->SetPowered(Light->bEmergency);
			}
		}
	}
}

void ALostPlace::Hunt()
{
	if (!Visitor || Visitor->IsDead())
	{
		return;
	}
	for (const AEnemySpawner* Spawner : Spawners)
	{
		for (const AShiftEnemy* Enemy : Spawner ? Spawner->GetAliveEnemies() : TArray<AShiftEnemy*>())
		{
			if (AShiftEnemyController* Brain = Enemy->GetController<AShiftEnemyController>())
			{
				Brain->Investigate(Visitor->GetActorLocation());
			}
		}
	}
}

void ALostPlace::BringBoss()
{
	if (!Visitor || Visitor->IsDead() || !BossClass)
	{
		return;
	}
	const AEnemySpawner* Farthest = nullptr;
	for (const AEnemySpawner* Spawner : Spawners)
	{
		if (Spawner && (!Farthest || Spawner->GetDistanceTo(Visitor) > Farthest->GetDistanceTo(Visitor)))
		{
			Farthest = Spawner;
		}
	}
	if (Farthest)
	{
		Boss = AShiftManager::SpawnBossAt(Farthest, BossClass);
		UGameplayStatics::PlaySound2D(this, BossSound);
	}
}

void ALostPlace::Leave()
{
	GetWorldTimerManager().ClearTimer(HuntTimer);
	GetWorldTimerManager().ClearTimer(BossTimer);
	AGuardCharacter* Guard = Visitor;
	Visitor = nullptr;
	if (!Guard || !ReturnPoint)
	{
		return;
	}

	const float Yaw = ReturnPoint->GetActorRotation().Yaw;
	Put(Guard, ReturnPoint->GetActorLocation(), Yaw, Yaw);
	if (const APlayerController* Controller = Guard->GetController<APlayerController>(); Controller && Controller->PlayerCameraManager)
	{
		Controller->PlayerCameraManager->StartCameraFade(1.f, 0.f, 0.8f, FLinearColor::Black); // Out of the dark.
	}
	UGameplayStatics::PlaySound2D(this, LeaveSound);
	for (AEnemySpawner* Spawner : Spawners)
	{
		if (Spawner)
		{
			Spawner->RemoveEnemies();
		}
	}
	if (Boss)
	{
		Boss->Destroy();
		Boss = nullptr;
	}
	if (RoomCopy)
	{
		RoomCopy->Destroy(); // Its lamps are child actors and go with it.
		RoomCopy = nullptr;
	}
}
