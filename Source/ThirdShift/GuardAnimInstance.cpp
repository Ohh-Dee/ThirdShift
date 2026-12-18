// Third Shift

#include "GuardAnimInstance.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Components/CapsuleComponent.h"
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
	GuardWeaponIndex = Weapon ? Weapon->Data.PoseIndex : 0;   // The pose, not the slot: the SMG in slot 3 is held like the shotgun.

	const double Pitch = FRotator::NormalizeAxis(Guard->GetBaseAimRotation().Pitch - Guard->GetActorRotation().Pitch);
	GuardAimPitch = FMath::GetMappedRangeValueClamped(FVector2D(-90.0, 90.0), FVector2D(-0.8, 0.8), Pitch);

	// The left hand goes to the pump of the shotgun, wherever the right hand is holding the gun.
	static const FName LeftHandGrip(TEXT("LeftHandGrip"));
	if (Weapon && Weapon->GetModel()->DoesSocketExist(LeftHandGrip))
	{
		const FTransform Grip = Weapon->GetModel()->GetSocketTransform(LeftHandGrip);
		const USkeletalMeshComponent* Body = Guard->GetMesh();
		PumpHandOffset = Body->GetSocketTransform(TEXT("hand_r")).InverseTransformPosition(Grip.GetLocation());
		PumpHandRotation = Grip.GetRelativeTransform(Body->GetComponentTransform()).Rotator();
	}

	UpdateFeet(Guard, DeltaSeconds);

	// Hands on the ledge while vaulting or climbing.
	const USkeletalMeshComponent* Body = Guard->GetMesh();
	HandIKAlpha = Guard->GetLedgeHandAlpha();
	HandTargetL = Body->GetComponentTransform().InverseTransformPosition(Guard->GetLedgeHand(true));
	HandTargetR = Body->GetComponentTransform().InverseTransformPosition(Guard->GetLedgeHand(false));
}

void UGuardAnimInstance::UpdateFeet(const AGuardCharacter* Guard, float DeltaSeconds)
{
	const USkeletalMeshComponent* Body = Guard->GetMesh();
	const UCharacterMovementComponent* Movement = Guard->GetCharacterMovement();
	const bool bOnGround = Movement && Movement->IsMovingOnGround() && !Guard->IsVaulting() && !Guard->IsDead();
	FootIKAlpha = FMath::FInterpTo(FootIKAlpha, bOnGround ? 1.f : 0.f, DeltaSeconds, 10.f);

	// Where the capsule thinks the ground is: the bottom of the capsule.
	const float Half = Guard->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const float Ground = Guard->GetActorLocation().Z - Half;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(FootIK), false, Guard);
	struct FFoot { FName Bone; float* Offset; FVector* Shift; FRotator* Turn; };
	FFoot Feet[] = { { TEXT("foot_l"), &FootOffsetL, &FootShiftL, &FootRotationL }, { TEXT("foot_r"), &FootOffsetR, &FootShiftR, &FootRotationR } };
	for (FFoot& Foot : Feet)
	{
		const FVector Animated = Body->GetSocketLocation(Foot.Bone);
		FHitResult Hit;
		float Offset = 0.f;
		FRotator Turn = FRotator::ZeroRotator;
		// Feel from knee height down past the sole. The hit tells how much higher or lower the ground under this foot is.
		if (bOnGround && GetWorld()->LineTraceSingleByChannel(Hit, FVector(Animated.X, Animated.Y, Ground + FootReach), FVector(Animated.X, Animated.Y, Ground - FootReach), ECC_Visibility, Params)
			&& Hit.ImpactNormal.Z > 0.6f)
		{
			Offset = FMath::Clamp(Hit.ImpactPoint.Z - Ground, -FootReach, FootReach);
			// Lay the sole on the slope: tip it forward or back (pitch) and sideways (roll).
			const FVector Normal = Guard->GetActorTransform().InverseTransformVectorNoScale(Hit.ImpactNormal);
			Turn = FRotator(-FMath::RadiansToDegrees(FMath::Atan2(Normal.X, Normal.Z)), 0.f, FMath::RadiansToDegrees(FMath::Atan2(Normal.Y, Normal.Z)));
		}
		*Foot.Offset = FMath::FInterpTo(*Foot.Offset, Offset, DeltaSeconds, FootSpeed);
		*Foot.Turn = FMath::RInterpTo(*Foot.Turn, Turn, DeltaSeconds, FootSpeed);
	}
	// The hips go down as far as the lower foot needs, so it can reach. The higher foot then bends its knee.
	// Only the X and Y of the feet are read, never their height, so the result does not feed back into itself.
	PelvisOffset = FMath::Min3(FootOffsetL, FootOffsetR, 0.f);
	PelvisShift = FVector(0.f, 0.f, PelvisOffset);
	for (FFoot& Foot : Feet)
	{
		*Foot.Shift = FVector(0.f, 0.f, *Foot.Offset);
	}
}
