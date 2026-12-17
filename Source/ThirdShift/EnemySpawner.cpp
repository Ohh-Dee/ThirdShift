// Third Shift

#include "EnemySpawner.h"
#include "Components/BillboardComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SceneComponent.h"
#include "GuardCharacter.h"
#include "Kismet/GameplayStatics.h"
#include "ShiftEnemy.h"
#include "ShiftManager.h"
#include "TimerManager.h"

AEnemySpawner::AEnemySpawner()
{
	PrimaryActorTick.bCanEverTick = false;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	EnemyClass = AShiftEnemy::StaticClass();

#if WITH_EDITORONLY_DATA
	// An icon in the editor, so you can find and click the spawner. It does not exist in the game.
	if (UBillboardComponent* Icon = CreateEditorOnlyDefaultSubobject<UBillboardComponent>(TEXT("Icon")))
	{
		Icon->SetupAttachment(RootComponent);
		Icon->SetRelativeLocation(FVector(0.f, 0.f, 60.f));
	}
#endif
}

void AEnemySpawner::BeginPlay()
{
	Super::BeginPlay();

	if (bSpawnOnTimer)
	{
		StartTimer(SpawnInterval);
	}
	if (Trigger)
	{
		Trigger->OnActorBeginOverlap.AddDynamic(this, &AEnemySpawner::HandleTrigger);
	}
	if (AShiftManager* Manager = AShiftManager::GetShiftManager(this); Manager && bReactsToBlackout)
	{
		Manager->OnPowerOut.AddDynamic(this, &AEnemySpawner::HandlePowerOut);
	}
}

void AEnemySpawner::StartTimer(float Interval)
{
	GetWorldTimerManager().SetTimer(SpawnTimer, this, &AEnemySpawner::HandleTimer, Interval, true);
}

void AEnemySpawner::HandleTimer()
{
	const AShiftManager* Manager = AShiftManager::GetShiftManager(this);
	if (Manager && Manager->bShiftOver)
	{
		GetWorldTimerManager().ClearTimer(SpawnTimer); // The night is over.
		return;
	}
	SpawnEnemies(1);
}

void AEnemySpawner::HandleTrigger(AActor* OverlappedActor, AActor* OtherActor)
{
	if (OtherActor && OtherActor->IsA<AGuardCharacter>())
	{
		Trigger->OnActorBeginOverlap.RemoveDynamic(this, &AEnemySpawner::HandleTrigger); // Only once.
		SpawnEnemies(TriggerCount);
	}
}

void AEnemySpawner::HandlePowerOut()
{
	MaxAlive += PowerOutExtra;
	SpawnEnemies(PowerOutExtra);
	StartTimer(PowerOutInterval); // Replaces the normal timer.
}

void AEnemySpawner::RemoveEnemies()
{
	for (const TWeakObjectPtr<AShiftEnemy>& Enemy : Spawned)
	{
		if (Enemy.IsValid())
		{
			Enemy->Destroy();
		}
	}
	Spawned.Reset();
}

TArray<AShiftEnemy*> AEnemySpawner::GetAliveEnemies() const
{
	TArray<AShiftEnemy*> Alive;
	for (const TWeakObjectPtr<AShiftEnemy>& Enemy : Spawned)
	{
		if (Enemy.IsValid() && !Enemy->IsDead())
		{
			Alive.Add(Enemy.Get());
		}
	}
	return Alive;
}

int32 AEnemySpawner::GetAliveCount() const
{
	return GetAliveEnemies().Num();
}

bool AEnemySpawner::IsPlayerTooClose() const
{
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	return Player && GetDistanceTo(Player) < MinPlayerDistance;
}

int32 AEnemySpawner::SpawnEnemies(int32 Count)
{
	if (!EnemyClass || IsPlayerTooClose())
	{
		return 0;
	}

	// Forget enemies whose bodies are gone, or the list would grow all night.
	Spawned.RemoveAll([](const TWeakObjectPtr<AShiftEnemy>& Enemy) { return !Enemy.IsValid(); });

	// The spawner stands on the floor, but a character's position is its middle. Move up by half its height.
	const float HalfHeight = GetDefault<AShiftEnemy>(EnemyClass)->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FTransform Where(FRotator(0.f, GetActorRotation().Yaw, 0.f), GetActorLocation() + FVector(0.f, 0.f, HalfHeight + 2.f));

	FActorSpawnParameters Params;
	// Move it a little if the spot is taken. If there is really no room, do not spawn.
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;

	int32 Made = 0;
	while (Made < Count && GetAliveCount() < MaxAlive)
	{
		AShiftEnemy* Enemy = GetWorld()->SpawnActor<AShiftEnemy>(EnemyClass, Where, Params);
		if (!Enemy)
		{
			break;
		}
		Spawned.Add(Enemy);
		++Made;
	}
	return Made;
}
