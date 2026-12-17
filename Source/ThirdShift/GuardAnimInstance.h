// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "GuardAnimInstance.generated.h"

/**
 * The parent class for the guard's Animation Blueprint. It copies the guard's state into simple
 * variables every frame, so the graph only has to read them.
 */
UCLASS()
class THIRDSHIFT_API UGuardAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	/** Walking speed over the ground, in cm per second. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Animation")
	float Speed = 0.f;

	/** Which way the guard walks compared to where the body faces: 0 = forward, 90 = right, -90 = left. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Animation")
	float Direction = 0.f;

	/** How far up or down the player looks, for an Aim Offset. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Animation")
	float AimPitch = 0.f;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Animation")
	bool bIsAiming = false;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Animation")
	bool bIsSprinting = false;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Animation")
	bool bAtDesk = false;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Animation")
	bool bIsDead = false;

	virtual void NativeUpdateAnimation(float DeltaSeconds) override;
};
