// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RoomVariant.generated.h"

/**
 * One version of a room (normal office, wrong office, plant room...).
 *
 * All versions of a room stand in exactly the same place. Only one is "active" at a time;
 * the others are invisible and cannot be touched. AShiftRoom decides which one is active.
 * The walls, furniture and lights live in Blueprint children of this class.
 */
UCLASS(Blueprintable)
class THIRDSHIFT_API ARoomVariant : public AActor
{
	GENERATED_BODY()

public:
	ARoomVariant();

	/** Show this version of the room and make it solid, or hide it and let things pass through. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Room")
	void SetVariantActive(bool bActive);

	UFUNCTION(BlueprintPure, Category = "ThirdShift|Room")
	bool IsVariantActive() const { return bVariantActive; }

protected:
	/** Runs in Blueprint after the switch. Use it for sounds, flickering lights and so on. */
	UFUNCTION(BlueprintImplementableEvent, Category = "ThirdShift|Room", meta = (DisplayName = "On Variant Active Changed"))
	void ReceiveVariantActiveChanged(bool bActive);

private:
	bool bVariantActive = true;
};
