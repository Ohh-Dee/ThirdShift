// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "ShiftEnemy.h"
#include "ShiftEnemyController.h"
#include "EyeCarrier.generated.h"

class USpotLightComponent;
class UStaticMeshComponent;

/**
 * Carries an eye where its head should be. It never attacks. It follows the player at a distance and stares, and
 * every second of staring raises the suspicion. Break its line of sight, or shoot it (which is loud).
 */
UCLASS(Blueprintable)
class THIRDSHIFT_API AEyeCarrier : public AShiftEnemy
{
	GENERATED_BODY()

public:
	AEyeCarrier();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|EyeCarrier")
	TObjectPtr<UStaticMeshComponent> Eye;

	/** The beam of the eye. Shows the player where it is looking. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|EyeCarrier")
	TObjectPtr<USpotLightComponent> Gaze;

	/** Suspicion per second while it sees the player. The meter holds 100. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|EyeCarrier", meta = (ClampMin = "0"))
	float SuspicionPerSecond = 12.f;

	/** It comes this close and then stands still, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|EyeCarrier")
	float StareDistance = 500.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|EyeCarrier")
	FLinearColor SearchColor = FLinearColor(0.75f, 0.9f, 1.f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|EyeCarrier")
	FLinearColor StareColor = FLinearColor(1.f, 0.12f, 0.05f);

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|EyeCarrier")
	bool bStaring = false;

	virtual void SetChasing(bool bChasing) override;

protected:
	virtual void BeginPlay() override;
	virtual void Die() override;
};

/** The eye-carrier's brain: the normal one, but "chasing" means staring. */
UCLASS(Blueprintable)
class THIRDSHIFT_API AEyeCarrierController : public AShiftEnemyController
{
	GENERATED_BODY()

protected:
	virtual void TickChase(float DeltaTime) override;
};
