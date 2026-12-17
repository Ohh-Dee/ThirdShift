// Third Shift

#include "ShiftEnemyController.h"
#include "GuardCharacter.h"
#include "Navigation/PathFollowingComponent.h"
#include "NavigationSystem.h"
#include "Perception/AIPerceptionComponent.h"
#include "Perception/AISenseConfig_Hearing.h"
#include "Perception/AISenseConfig_Sight.h"
#include "Perception/AISense_Hearing.h"
#include "Perception/AISense_Sight.h"
#include "ShiftEnemy.h"

AShiftEnemyController::AShiftEnemyController()
{
	PrimaryActorTick.bCanEverTick = true;

	Senses = CreateDefaultSubobject<UAIPerceptionComponent>(TEXT("Senses"));
	SetPerceptionComponent(*Senses);
	Sight = CreateDefaultSubobject<UAISenseConfig_Sight>(TEXT("Sight"));
	Hearing = CreateDefaultSubobject<UAISenseConfig_Hearing>(TEXT("Hearing"));

	// Unreal can sort actors into friends and enemies. We have no teams, so notice everyone
	// and pick out the guard ourselves.
	for (FAISenseAffiliationFilter* Filter : { &Sight->DetectionByAffiliation, &Hearing->DetectionByAffiliation })
	{
		Filter->bDetectEnemies = true;
		Filter->bDetectNeutrals = true;
		Filter->bDetectFriendlies = true;
	}
	Senses->ConfigureSense(*Sight);
	Senses->ConfigureSense(*Hearing);
	Senses->SetDominantSense(UAISense_Sight::StaticClass());
}

void AShiftEnemyController::OnPossess(APawn* InPawn)
{
	Super::OnPossess(InPawn);

	// Copy the numbers now, because a Blueprint child may have changed them.
	Sight->SightRadius = SightRadius;
	Sight->LoseSightRadius = LoseSightRadius;
	Sight->PeripheralVisionAngleDegrees = SightHalfAngle;
	Hearing->HearingRange = HearingRange;
	Senses->ConfigureSense(*Sight);
	Senses->ConfigureSense(*Hearing);
	Senses->OnTargetPerceptionUpdated.AddUniqueDynamic(this, &AShiftEnemyController::HandlePerception);

	Home = InPawn->GetActorLocation();
	StartWander();
}

void AShiftEnemyController::HandlePerception(AActor* Actor, FAIStimulus Stimulus)
{
	if (Stimulus.Type == UAISense::GetSenseID<UAISense_Sight>())
	{
		const AGuardCharacter* Guard = Cast<AGuardCharacter>(Actor);
		if (!Guard)
		{
			return; // It saw another enemy.
		}
		if (Stimulus.WasSuccessfullySensed() && !Guard->IsDead())
		{
			StartChase(Actor);
		}
		else if (Target == Actor)
		{
			// Lost sight of the player: search where they were last seen.
			Target.Reset();
			State = EEnemyState::Wander;
			Investigate(Stimulus.StimulusLocation);
		}
	}
	else if (Stimulus.WasSuccessfullySensed() && !IgnoredNoises.Contains(Stimulus.Tag))
	{
		Investigate(Stimulus.StimulusLocation);
	}
}

void AShiftEnemyController::StartWander()
{
	State = EEnemyState::Wander;
	WaitLeft = FMath::FRandRange(IdleTimeMin, IdleTimeMax);
	if (AShiftEnemy* Enemy = GetPawn<AShiftEnemy>())
	{
		Enemy->SetChasing(false);
	}
}

void AShiftEnemyController::Investigate(const FVector& Location)
{
	if (State == EEnemyState::Chase || !GetPawn())
	{
		return;
	}
	State = EEnemyState::Investigate;
	WaitLeft = SearchTime;
	MoveToLocation(Location, 60.f);
}

void AShiftEnemyController::Forget()
{
	if (State == EEnemyState::Wander || !GetPawn())
	{
		return;
	}
	Target.Reset();
	StopMovement();
	StartWander();
	MoveToLocation(Home, 60.f);
}

void AShiftEnemyController::StartChase(AActor* NewTarget)
{
	Target = NewTarget;
	State = EEnemyState::Chase;
	if (AShiftEnemy* Enemy = GetPawn<AShiftEnemy>())
	{
		Enemy->SetChasing(true);
	}
}

void AShiftEnemyController::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (!GetPawn())
	{
		return;
	}
	if (State == EEnemyState::Chase)
	{
		TickChase(DeltaTime);
		return;
	}

	// Wandering and searching both mean: walk somewhere, stand still for a moment, then decide again.
	if (GetMoveStatus() != EPathFollowingStatus::Idle)
	{
		return;
	}
	WaitLeft -= DeltaTime;
	if (WaitLeft > 0.f)
	{
		return;
	}
	if (State == EEnemyState::Investigate)
	{
		StartWander(); // Nothing here.
	}
	else
	{
		StrollSomewhere();
	}
}

void AShiftEnemyController::TickChase(float DeltaTime)
{
	AShiftEnemy* Enemy = GetPawn<AShiftEnemy>();
	AActor* Prey = Target.Get();
	const AGuardCharacter* Guard = Cast<AGuardCharacter>(Prey);
	if (!Enemy || !Guard || Guard->IsDead())
	{
		Forget();
		return;
	}

	if (Enemy->IsInAttackRange(Prey))
	{
		// Close enough: stand still, turn to the player and swing.
		StopMovement();
		FRotator Facing = (Prey->GetActorLocation() - Enemy->GetActorLocation()).Rotation();
		Facing.Pitch = 0.f;
		Enemy->SetActorRotation(FMath::RInterpTo(Enemy->GetActorRotation(), Facing, DeltaTime, 6.f));
		Enemy->TryAttack(Prey);
	}
	else if (GetMoveStatus() == EPathFollowingStatus::Idle)
	{
		// The path updates by itself while the player walks, so this is only needed once.
		MoveToActor(Prey, Enemy->AttackRange * 0.5f);
	}
}

void AShiftEnemyController::StrollSomewhere()
{
	WaitLeft = FMath::FRandRange(IdleTimeMin, IdleTimeMax); // For after the walk.

	const UNavigationSystemV1* NavSystem = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	FNavLocation Destination;
	if (NavSystem && NavSystem->GetRandomReachablePointInRadius(Home, WanderRadius, Destination))
	{
		MoveToLocation(Destination.Location);
	}
}

void AShiftEnemyController::OnMoveCompleted(FAIRequestID RequestID, const FPathFollowingResult& Result)
{
	Super::OnMoveCompleted(RequestID, Result);

	// A noise behind a sealed door cannot be reached. Then it searches from where it stopped.
	if (State == EEnemyState::Investigate)
	{
		WaitLeft = SearchTime;
	}
}
