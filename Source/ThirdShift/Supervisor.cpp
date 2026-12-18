// Third Shift

#include "Supervisor.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimSequenceBase.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/DamageEvents.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GuardCharacter.h"
#include "Kismet/GameplayStatics.h"
#include "SafeRoom.h"
#include "TimerManager.h"
#include "Components/StaticMeshComponent.h"
#include "NavigationSystem.h"
#include "Navigation/PathFollowingComponent.h"

ASupervisor::ASupervisor()
{
	// Faster than a zombie, slower than a walking guard (400). You can get away, but not stand still.
	// Oscar found 220/330 too fast (2026-12-17).
	WalkSpeed = 160.f;
	ChaseSpeed = 260.f;
	AttackDamage = 45.f;
	AttackRange = 150.f;
	HeadshotMultiplier = 3.f;
	MaxHealth = 1000.f;
	AIControllerClass = ASupervisorController::StaticClass();

	// Only for show: the hands hold them, bullets hit the body.
	for (TObjectPtr<UStaticMeshComponent>* Held : { &Clipboard, &Pen })
	{
		*Held = CreateDefaultSubobject<UStaticMeshComponent>(Held == &Clipboard ? TEXT("Clipboard") : TEXT("Pen"));
		(*Held)->SetupAttachment(GetMesh(), Held == &Clipboard ? TEXT("hand_l") : TEXT("hand_r"));
		(*Held)->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		(*Held)->SetCanEverAffectNavigation(false);
	}
}

void ASupervisor::BeginPlay()
{
	Super::BeginPlay();
	Home = GetActorLocation();
	if (AppearSound)
	{
		UGameplayStatics::PlaySound2D(this, AppearSound); // Not at his place: the player must hear it wherever he is.
	}
	Clipboard->SetVisibility(bClipboardRules && Clipboard->GetStaticMesh());
	Pen->SetVisibility(bClipboardRules && Pen->GetStaticMesh());
	if (bClipboardRules)
	{
		SetMood(ESupervisorMood::Writing);
	}
}

void ASupervisor::SetMood(ESupervisorMood NewMood)
{
	const ESupervisorMood Old = Mood;
	Mood = NewMood;
	UAnimInstance* Animation = GetMesh()->GetAnimInstance();
	if (Animation)
	{
		Animation->StopSlotAnimation(0.25f, TEXT("DefaultSlot"));
	}
	SetActorHiddenInGame(Mood == ESupervisorMood::Gone);
	SetActorEnableCollision(Mood != ESupervisorMood::Gone);
	switch (Mood)
	{
	case ESupervisorMood::Writing:
		MoodLeft = FMath::FRandRange(WritingTime.X, FMath::Max(WritingTime.X, WritingTime.Y));
		CurrentClickInterval = ClickInterval;
		NextClick = CurrentClickInterval;
		GetCharacterMovement()->MaxWalkSpeed = StepDistance / StepTime;
		if (Animation && WritingAnimation)
		{
			Animation->PlaySlotAnimationAsDynamicMontage(WritingAnimation, TEXT("DefaultSlot"), 0.3f, 0.3f, 1.f, 10000);
		}
		break;
	case ESupervisorMood::Lowered:
		MoodLeft = LoweredTime;
		UGameplayStatics::PlaySoundAtLocation(this, LowerSound, GetActorLocation());
		break;
	case ESupervisorMood::Furious:
		WaitAtDoor = 0.f;
		GetCharacterMovement()->MaxWalkSpeed = FuriousSpeed;
		if (Old != ESupervisorMood::Furious)
		{
			UGameplayStatics::PlaySoundAtLocation(this, FuriousSound, GetActorLocation(), 1.f, VoicePitch);
		}
		break;
	case ESupervisorMood::Gone:
		MoodLeft = GoneTime;
		break;
	}
}

void ASupervisor::TickClipboard(float DeltaTime, AShiftEnemyController* Brain)
{
	const AGuardCharacter* Guard = Cast<AGuardCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (bStunned || IsDead() || !Brain || !Guard)
	{
		return;
	}
	MoodLeft -= DeltaTime;
	switch (Mood)
	{
	case ESupervisorMood::Writing:
		if (IsInAttackRange(Guard) && !Guard->IsDead())
		{
			Brain->StopMovement();
			TryAttack(const_cast<AGuardCharacter*>(Guard));
		}
		if (StepLeft > 0.f)
		{
			StepLeft -= DeltaTime;
			if (StepLeft <= 0.f)
			{
				Brain->StopMovement();
			}
		}
		NextClick -= DeltaTime;
		if (NextClick <= 0.f && !Guard->IsDead())
		{
			// Click. Then one quick step toward you, along the paths the navigation knows, so never through a wall.
			UGameplayStatics::PlaySoundAtLocation(this, PenClickSound, Pen->GetComponentLocation());
			CurrentClickInterval = FMath::Max(MinClickInterval, CurrentClickInterval * 0.97f);
			NextClick = CurrentClickInterval;
			StepLeft = StepTime;
			Brain->MoveToActor(const_cast<AGuardCharacter*>(Guard), AttackRange * 0.5f);
		}
		if (MoodLeft <= 0.f && StepLeft <= 0.f)
		{
			Brain->StopMovement();
			SetMood(ESupervisorMood::Lowered);
		}
		break;
	case ESupervisorMood::Lowered:
		if (MoodLeft <= 0.f)
		{
			SetMood(ESupervisorMood::Furious);
		}
		break;
	case ESupervisorMood::Furious:
		if (ASafeRoom::IsPlayerLockedIn(this))
		{
			// He cannot get in. He waits, and then he is gone, as if he went around a corner.
			WaitAtDoor += DeltaTime;
			if (WaitAtDoor >= DoorWaitTime)
			{
				Brain->StopMovement();
				Brain->Forget();
				SetMood(ESupervisorMood::Gone);
				SetActorLocation(Home, false, nullptr, ETeleportType::ResetPhysics);
			}
		}
		else
		{
			WaitAtDoor = 0.f;
		}
		break;
	case ESupervisorMood::Gone:
		if (MoodLeft <= 0.f)
		{
			SetMood(ESupervisorMood::Writing);
		}
		break;
	}
}

float ASupervisor::TakeDamage(float Damage, const FDamageEvent& DamageEvent, AController* EventInstigator, AActor* DamageCauser)
{
	if (bStunned)
	{
		return 0.f;
	}
	bool bHead = false;
	if (DamageEvent.IsOfType(FPointDamageEvent::ClassID))
	{
		bHead = HeadBones.Contains(static_cast<const FPointDamageEvent&>(DamageEvent).HitInfo.BoneName);
	}
	if (bClipboardRules)
	{
		switch (Mood)
		{
		case ESupervisorMood::Gone:
			return 0.f;
		case ESupervisorMood::Writing:
			SetMood(ESupervisorMood::Furious);	// You interrupted him. Bad idea.
			return 0.f;
		case ESupervisorMood::Lowered:
			if (!bHead)
			{
				return 0.f;			// Only the head counts now.
			}
			break;
		case ESupervisorMood::Furious:
			break;
		}
	}
	const float Taken = Super::TakeDamage(Damage, DamageEvent, EventInstigator, DamageCauser);
	if (!IsDead() && (MaxHealth - Health >= StunDamage || (bHead && bHeadshotDazes && Taken > 0.f)))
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
	UAnimInstance* Animation = GetMesh()->GetAnimInstance();
	if (bStunned)
	{
		UGameplayStatics::PlaySoundAtLocation(this, DazeSound, GetActorLocation());
		if (Animation && DazeAnimation)
		{
			const int32 Loops = FMath::CeilToInt32(StunTime * DazeAnimationSpeed / FMath::Max(0.1f, DazeAnimation->GetPlayLength())) + 1;
			Animation->PlaySlotAnimationAsDynamicMontage(DazeAnimation, TEXT("DefaultSlot"), 0.2f, 0.4f, DazeAnimationSpeed, Loops);
		}
		CancelAttack();
		GetCharacterMovement()->DisableMovement();
		GetWorldTimerManager().SetTimer(StunTimer, this, &ASupervisor::HandleStunOver, StunTime, false);
	}
	else
	{
		if (Animation)
		{
			Animation->StopSlotAnimation(0.4f, TEXT("DefaultSlot"));
		}
		GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	}
	ReceiveStunChanged(bStunned);
}

void ASupervisor::HandleStunOver()
{
	SetStunned(false);
	if (bClipboardRules)
	{
		if (AShiftEnemyController* Brain = GetController<AShiftEnemyController>())
		{
			Brain->Forget();
		}
		SetMood(ESupervisorMood::Writing);	// He found his pen again.
	}
}

ASupervisorController::ASupervisorController()
{
	IgnoredNoises = { TEXT("Gunfire") };
	SearchTime = 2.f;
}

void ASupervisorController::Tick(float DeltaTime)
{
	ASupervisor* Boss = GetPawn<ASupervisor>();
	if (Boss && Boss->bClipboardRules)
	{
		Boss->TickClipboard(DeltaTime, this);
		if (Boss->GetMood() != ESupervisorMood::Furious)
		{
			// Writing, waiting or gone: no normal chasing. Seeing you only makes him write faster.
			if (State == EEnemyState::Chase)
			{
				Target.Reset();
				State = EEnemyState::Wander;
			}
			return;
		}
		// Furious: he always knows where you are.
		APawn* Guard = UGameplayStatics::GetPlayerPawn(this, 0);
		if (State != EEnemyState::Chase && Guard && !ASafeRoom::IsPlayerLockedIn(this))
		{
			StartChase(Guard);
		}
		Super::Tick(DeltaTime);
		Boss->GetCharacterMovement()->MaxWalkSpeed = Boss->FuriousSpeed;
		return;
	}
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
