// Third Shift

#include "GuardAnimInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "GuardCharacter.h"
#include "Weapon.h"

void UGuardAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);

	// Empty in the Animation Blueprint preview window, where there is no guard.
	const AGuardCharacter* Guard = Cast<AGuardCharacter>(TryGetPawnOwner());
	if (!Guard)
	{
		return;
	}

	const AWeapon* Weapon = Guard->GetEquippedWeapon();
	GuardAimWeight = FMath::FInterpTo(GuardAimWeight, Guard->IsAiming() ? 1.0 : 0.0, DeltaSeconds, BlendSpeed);
	GuardReloadWeight = FMath::FInterpTo(GuardReloadWeight, Weapon && Weapon->IsReloading() ? 1.0 : 0.0, DeltaSeconds, BlendSpeed);
	GuardWeaponIndex = FMath::Max(0, Guard->GetEquippedIndex());

	const double Pitch = FRotator::NormalizeAxis(Guard->GetBaseAimRotation().Pitch - Guard->GetActorRotation().Pitch);
	GuardAimPitch = FMath::GetMappedRangeValueClamped(FVector2D(-90.0, 90.0), FVector2D(-0.8, 0.8), Pitch);

	// The left hand goes to the pump of the shotgun, wherever the right hand is holding the gun.
	static const FName LeftHandGrip(TEXT("LeftHandGrip"));
	if (Weapon && Weapon->Mesh->DoesSocketExist(LeftHandGrip))
	{
		const FTransform Grip = Weapon->Mesh->GetSocketTransform(LeftHandGrip);
		const USkeletalMeshComponent* Body = Guard->GetMesh();
		PumpHandOffset = Body->GetSocketTransform(TEXT("hand_r")).InverseTransformPosition(Grip.GetLocation());
		PumpHandRotation = Grip.GetRelativeTransform(Body->GetComponentTransform()).Rotator();
	}
}
