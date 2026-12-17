// Third Shift

#include "ShiftEnemy.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimSequenceBase.h"
#include "BodyPartsComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/DamageEvents.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "ShiftEnemyController.h"
#include "TimerManager.h"

AShiftEnemy::AShiftEnemy()
{
	PrimaryActorTick.bCanEverTick = false;

	GetCapsuleComponent()->InitCapsuleSize(35.f, 90.f);
	// A preset from this project: the capsule blocks walking but lets bullets through to the body.
	GetCapsuleComponent()->SetCollisionProfileName(TEXT("EnemyCapsule"));

	bUseControllerRotationYaw = false;
	GetCharacterMovement()->bOrientRotationToMovement = true;
	GetCharacterMovement()->RotationRate = FRotator(0.f, 180.f, 0.f);
	GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;
	GetCharacterMovement()->bUseRVOAvoidance = true; // Enemies walk around each other.

	BodyParts = CreateDefaultSubobject<UBodyPartsComponent>(TEXT("BodyParts"));

	AIControllerClass = AShiftEnemyController::StaticClass();
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
}

void AShiftEnemy::BeginPlay()
{
	if (Bodies.Num() > 0)
	{
		// All bodies use Manny's skeleton, so the animation goes on as if nothing happened.
		static int32 Next = FMath::Rand(); // "static": all enemies share this one number, and it is kept.
		if (USkeletalMesh* Body = Bodies[(Next++ & MAX_int32) % Bodies.Num()])
		{
			GetMesh()->SetSkeletalMeshAsset(Body);
		}
	}
	Super::BeginPlay();
	Health = MaxHealth;
	SetChasing(false);
	OwnPitch = VoicePitch * FMath::FRandRange(0.9f, 1.1f);
	GetWorldTimerManager().SetTimer(MoanTimer, this, &AShiftEnemy::Moan, FMath::FRandRange(0.5f, IdleSoundInterval.Y), false);

	// Enemies can squeeze past each other. If they were solid to each other, one that stands still in a doorway
	// would lock out all the others. Avoidance (see the constructor) still keeps them apart where there is room.
	for (TActorIterator<AShiftEnemy> It(GetWorld()); It; ++It)
	{
		if (*It != this)
		{
			GetCapsuleComponent()->IgnoreActorWhenMoving(*It, true);
			It->GetCapsuleComponent()->IgnoreActorWhenMoving(this, true);
		}
	}
}

void AShiftEnemy::Hurry(float Factor)
{
	WalkSpeed *= Factor;
	ChaseSpeed *= Factor;
	GetCharacterMovement()->MaxWalkSpeed *= Factor;
	GetMesh()->GlobalAnimRateScale = Factor;
}

void AShiftEnemy::SetChasing(bool bNewChasing)
{
	GetCharacterMovement()->MaxWalkSpeed = bNewChasing ? ChaseSpeed : WalkSpeed;
	if (bNewChasing && !bChasing && HasActorBegunPlay())
	{
		Say(AlertSounds);
	}
	bChasing = bNewChasing;
}

void AShiftEnemy::Say(const TArray<TObjectPtr<USoundBase>>& Sounds)
{
	if (Sounds.Num() == 0 || (bIsDead && &Sounds != &DeathSounds))
	{
		return;
	}
	if (USoundBase* Sound = Sounds[FMath::RandRange(0, Sounds.Num() - 1)])
	{
		const FVector Mouth = GetMesh()->GetBoneIndex(TEXT("head")) != INDEX_NONE ? GetMesh()->GetSocketLocation(TEXT("head")) : GetActorLocation();
		UGameplayStatics::PlaySoundAtLocation(this, Sound, Mouth, 1.f, OwnPitch * FMath::FRandRange(0.95f, 1.05f));
	}
}

void AShiftEnemy::Moan()
{
	if (bIsDead)
	{
		return;
	}
	Say(IdleSounds);
	GetWorldTimerManager().SetTimer(MoanTimer, this, &AShiftEnemy::Moan, FMath::FRandRange(IdleSoundInterval.X, FMath::Max(IdleSoundInterval.X, IdleSoundInterval.Y)), false);
}

// --- Attack ---

bool AShiftEnemy::IsInAttackRange(const AActor* Target) const
{
	return Target && GetDistanceTo(Target) <= AttackRange;
}

bool AShiftEnemy::TryAttack(AActor* Target)
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (bIsDead || Now < NextAttackTime || !IsInAttackRange(Target))
	{
		return false;
	}

	NextAttackTime = Now + AttackInterval;
	AttackTarget = Target;
	GetWorldTimerManager().SetTimer(AttackTimer, this, &AShiftEnemy::LandAttack, AttackWindup, false);
	Say(AttackSounds);

	UAnimInstance* Animation = GetMesh()->GetAnimInstance();
	if (Animation && AttackAnimations.Num() > 0)
	{
		if (UAnimSequenceBase* Swing = AttackAnimations[FMath::RandRange(0, AttackAnimations.Num() - 1)])
		{
			Animation->PlaySlotAnimationAsDynamicMontage(Swing, TEXT("DefaultSlot"), 0.15f, 0.25f);
		}
	}
	return true;
}

void AShiftEnemy::CancelAttack()
{
	GetWorldTimerManager().ClearTimer(AttackTimer);
}

void AShiftEnemy::LandAttack()
{
	// Check the distance again: stepping back in time must save the player.
	AActor* Target = AttackTarget.Get();
	if (!bIsDead && IsInAttackRange(Target))
	{
		UGameplayStatics::ApplyDamage(Target, AttackDamage, GetController(), this, nullptr);
	}
}

// --- Health ---

float AShiftEnemy::TakeDamage(float Damage, const FDamageEvent& DamageEvent, AController* EventInstigator, AActor* DamageCauser)
{
	// Point damage knows which bone was hit.
	if (DamageEvent.IsOfType(FPointDamageEvent::ClassID))
	{
		const FPointDamageEvent& PointDamage = static_cast<const FPointDamageEvent&>(DamageEvent);
		if (HeadBones.Contains(PointDamage.HitInfo.BoneName))
		{
			Damage *= HeadshotMultiplier;
		}
	}

	const float Taken = Super::TakeDamage(Damage, DamageEvent, EventInstigator, DamageCauser);
	if (bIsDead || Taken <= 0.f)
	{
		return 0.f;
	}

	Health = FMath::Max(0.f, Health - Taken);
	if (Health <= 0.f)
	{
		Die();
	}
	else
	{
		Say(HurtSounds);
	}
	if (AShiftEnemyController* Brain = GetController<AShiftEnemyController>(); Brain && !bIsDead && EventInstigator && EventInstigator->GetPawn())
	{
		// Getting shot tells it where the shooter stands.
		Brain->Investigate(EventInstigator->GetPawn()->GetActorLocation());
	}
	return Taken;
}

void AShiftEnemy::Die()
{
	bIsDead = true;
	CancelAttack();
	GetWorldTimerManager().ClearTimer(MoanTimer);
	Say(DeathSounds);
	ReceiveDied();
	OnDied.Broadcast(this);

	GetCharacterMovement()->DisableMovement();
	DetachFromControllerPendingDestroy(); // The brain is gone; the body stays for a while.
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (GetMesh()->GetPhysicsAsset())
	{
		GetMesh()->SetCollisionProfileName(TEXT("Ragdoll"));
		GetMesh()->SetSimulatePhysics(true);
	}
	SetLifeSpan(CorpseTime);
}
