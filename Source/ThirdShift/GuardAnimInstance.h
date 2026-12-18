// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "GuardAnimInstance.generated.h"

/**
 * The parent class of ABP_NightGuard, our copy of Oscar's ABP_Guard.
 *
 * It does what "UpdateAimState" and "UpdateShotgunHandOffset" do in ABP_Guard, but reads the C++ guard instead
 * of BP_Guard. Tools/Unreal/build_guard_anim.py connects the graph to these variables.
 */
UCLASS()
class THIRDSHIFT_API UGuardAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	/** How far up or down the player looks: -0.8 to 0.8, as the Aim Offsets expect. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Animation")
	double GuardAimPitch = 0.0;

	/** 0 = arms walk along, 1 = arms aim. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Animation")
	double GuardAimWeight = 0.0;

	/** 1 while reloading. Frees the left hand from the gun. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Animation")
	double GuardReloadWeight = 0.0;

	/** 0 = pistol pose, 1 = shotgun pose. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Animation")
	int32 GuardWeaponIndex = 0;

	/** Where the left hand holds the shotgun, seen from the right hand. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Animation")
	FVector PumpHandOffset = FVector::ZeroVector;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Animation")
	FRotator PumpHandRotation = FRotator(45.f, 90.f, 90.f);

	// --- Feet and hands on the ground and on ledges (IK). See 9.7 in NIGHT-LOG.md for the nodes that use these. ---

	/** How far to move each foot (its ik_foot bone) up or down onto the ground, in the mesh's own space. Only Z is used. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|IK")
	FVector FootShiftL = FVector::ZeroVector;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|IK")
	FVector FootShiftR = FVector::ZeroVector;

	/** How each foot turns to lie flat on a slope or a step, added to the animation (world space). */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|IK")
	FRotator FootRotationL = FRotator::ZeroRotator;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|IK")
	FRotator FootRotationR = FRotator::ZeroRotator;

	/** How far the hips go down (negative) so the lower foot can reach the ground, in cm. As a vector for the node: (0, 0, cm). */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|IK")
	float PelvisOffset = 0.f;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|IK")
	FVector PelvisShift = FVector::ZeroVector;

	/** 1 when standing or walking on the ground, 0 in the air, while vaulting, and when dead. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|IK")
	float FootIKAlpha = 0.f;

	/** Where the hands grab a ledge during a vault or climb (component space), and how much (0 to 1). */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|IK")
	FVector HandTargetL = FVector::ZeroVector;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|IK")
	FVector HandTargetR = FVector::ZeroVector;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|IK")
	float HandIKAlpha = 0.f;

	/** How far down to feel for the ground under each foot, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|IK")
	float FootReach = 50.f;

	/** How fast the feet follow the ground. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|IK")
	float FootSpeed = 15.f;

	/** How fast the arms move between poses. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Animation")
	float BlendSpeed = 12.f;

	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

private:
	void UpdateFeet(const class AGuardCharacter* Guard, float DeltaSeconds);
	float FootOffsetL = 0.f;
	float FootOffsetR = 0.f;
};
