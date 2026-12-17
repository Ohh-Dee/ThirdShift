// Third Shift

#include "Supervisor.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GuardCharacter.h"
#include "Kismet/GameplayStatics.h"
#include "SafeRoom.h"
#include "TimerManager.h"

ASupervisor::ASupervisor()
{
	// Faster than a zombie, slower than a walking guard (400). You can get away, but not stand still.
	WalkSpeed = 220.f;
	ChaseSpeed = 330.f;
	AttackDamage = 45.f;
	AttackRange = 150.f;
	HeadshotMultiplier = 3.f;
	MaxHealth = 1000.f;
	AIControllerClass = ASupervisorController::StaticClass();
}

float ASupervisor::TakeDamage(float Damage, const FDamageEvent& DamageEvent, AController* EventInstigator, AActor* DamageCauser)
{
	if (bStunned)
	{
		return 0.f;
	}
	const float Taken = Super::TakeDamage(Damage, DamageEvent, EventInstigator, DamageCauser);
	if (!IsDead() && MaxHealth - Health >= StunDamage)
	{
		SetStunned(true);
	}
	return Taken;
}

void ASupervisor::SetStunned(bool bNewStunned)
{
	bStunned = bNewStunned;
	Health = MaxHealth; // Each stun has to be earned again.

	if (AController* Brain = GetController())
	{
		Brain->StopMovement();
		Brain->SetActorTickEnabled(!bStunned); // No ticking = no thinking.
	}
	if (bStunned)
	{
		CancelAttack();
		GetCharacterMovement()->DisableMovement();
		GetWorldTimerManager().SetTimer(StunTimer, this, &ASupervisor::HandleStunOver, StunTime, false);
	}
	else
	{
		GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	}
	ReceiveStunChanged(bStunned);
}

void ASupervisor::HandleStunOver()
{
	SetStunned(false);
}

ASupervisorController::ASupervisorController()
{
	IgnoredNoises = { TEXT("Gunfire") };
	SearchTime = 2.f;
}

void ASupervisorController::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	HuntLeft -= DeltaTime;
	if (HuntLeft > 0.f || State == EEnemyState::Chase)
	{
		return;
	}
	HuntLeft = HuntInterval;
	const AGuardCharacter* Guard = Cast<AGuardCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (Guard && !Guard->IsDead() && !ASafeRoom::IsPlayerLockedIn(this))
	{
		Investigate(Guard->GetActorLocation());
	}
}
