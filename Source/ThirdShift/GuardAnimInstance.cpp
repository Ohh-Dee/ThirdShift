// Third Shift

#include "GuardAnimInstance.h"
#include "GuardCharacter.h"

void UGuardAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);

	// Empty in the Animation Blueprint preview window, where there is no guard.
	const AGuardCharacter* Guard = Cast<AGuardCharacter>(TryGetPawnOwner());
	if (!Guard)
	{
		return;
	}

	const FVector Velocity = Guard->GetVelocity();
	Speed = Velocity.Size2D();
	Direction = Speed > 1.f ? FRotator::NormalizeAxis(Velocity.Rotation().Yaw - Guard->GetActorRotation().Yaw) : 0.f;
	AimPitch = FRotator::NormalizeAxis(Guard->GetBaseAimRotation().Pitch);
	bIsAiming = Guard->IsAiming();
	bIsSprinting = Guard->IsSprinting();
	bAtDesk = Guard->IsAtDesk();
	bIsDead = Guard->IsDead();
}
