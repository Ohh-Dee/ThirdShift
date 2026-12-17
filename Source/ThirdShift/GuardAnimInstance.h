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

	/** How fast the arms move between poses. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Animation")
	float BlendSpeed = 12.f;

	virtual void NativeUpdateAnimation(float DeltaSeconds) override;
};
