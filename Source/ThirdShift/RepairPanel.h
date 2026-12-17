// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RepairPanel.generated.h"

/** A power panel on the wall. The shift manager breaks it; a broken panel drains power faster. */
UCLASS(Blueprintable)
class THIRDSHIFT_API ARepairPanel : public AActor
{
	GENERATED_BODY()

public:
	ARepairPanel();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Panel")
	bool bIsBroken = false;

	/** Break the panel. Does nothing if it is already broken. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Panel")
	void BreakPanel();
};
