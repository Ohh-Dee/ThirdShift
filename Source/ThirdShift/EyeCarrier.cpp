// Third Shift

#include "EyeCarrier.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GuardCharacter.h"
#include "Navigation/PathFollowingComponent.h"
#include "ShiftManager.h"
#include "SuspicionComponent.h"

static const FName NeckBone(TEXT("neck_01"));

AEyeCarrier::AEyeCarrier()
{
	AIControllerClass = AEyeCarrierController::StaticClass();
	WalkSpeed = 110.f;
	ChaseSpeed = 160.f;
	MaxHealth = 4.f;

	Eye = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Eye"));
	Eye->SetupAttachment(GetMesh(), NeckBone);
	Eye->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	// The light hangs on the body, not on the neck, so walking does not make it shake.
	Gaze = CreateDefaultSubobject<USpotLightComponent>(TEXT("Gaze"));
	Gaze->SetupAttachment(RootComponent);
	Gaze->SetRelativeLocation(FVector(30.f, 0.f, 70.f));
	Gaze->SetOuterConeAngle(28.f);
	Gaze->SetInnerConeAngle(10.f);
	Gaze->SetAttenuationRadius(1200.f);
	Gaze->SetIntensity(6000.f);
}

void AEyeCarrier::BeginPlay()
{
	Super::BeginPlay();
	GetMesh()->HideBoneByName(TEXT("head"), PBO_None); // The eye takes its place.
}

void AEyeCarrier::SetChasing(bool bChasing)
{
	Super::SetChasing(bChasing);
	bStaring = bChasing;
	Gaze->SetLightColor(bStaring ? StareColor : SearchColor);
}

void AEyeCarrier::Die()
{
	Gaze->SetVisibility(false);
	Super::Die();
}

void AEyeCarrierController::TickChase(float DeltaTime)
{
	AEyeCarrier* Carrier = GetPawn<AEyeCarrier>();
	const AGuardCharacter* Guard = Cast<AGuardCharacter>(Target.Get());
	if (!Carrier || !Guard || Guard->IsDead())
	{
		Forget();
		return;
	}

	// This only runs while it sees the player: when the sight is lost, the state changes to Investigate.
	if (const AShiftManager* Manager = AShiftManager::GetShiftManager(this))
	{
		Manager->Suspicion->AddSuspicion(Carrier->SuspicionPerSecond * DeltaTime);
	}

	if (Carrier->GetDistanceTo(Guard) > Carrier->StareDistance)
	{
		if (GetMoveStatus() == EPathFollowingStatus::Idle)
		{
			MoveToActor(Target.Get(), Carrier->StareDistance * 0.8f);
		}
		return;
	}
	if (GetMoveStatus() != EPathFollowingStatus::Idle)
	{
		StopMovement();
	}
	FRotator Facing = (Guard->GetActorLocation() - Carrier->GetActorLocation()).Rotation();
	Facing.Pitch = 0.f;
	Carrier->SetActorRotation(FMath::RInterpTo(Carrier->GetActorRotation(), Facing, DeltaTime, 4.f));
}
