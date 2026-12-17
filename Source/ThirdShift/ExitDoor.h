// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ExitDoor.generated.h"

class ALostPlace;
class UBoxComponent;

/** The door with the red EXIT sign in a lost place. Walking through it leads back to the building. */
UCLASS(Blueprintable)
class THIRDSHIFT_API AExitDoor : public AActor
{
	GENERATED_BODY()

public:
	AExitDoor();

	/** Touching this takes the player back. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|LostPlace")
	TObjectPtr<UBoxComponent> Threshold;

	/** Filled in when the player arrives. */
	UPROPERTY(BlueprintReadWrite, Category = "ThirdShift|LostPlace")
	TObjectPtr<ALostPlace> Place;

private:
	UFUNCTION()
	void HandleOverlap(UPrimitiveComponent* Component, AActor* Other, UPrimitiveComponent* OtherComponent, int32 BodyIndex, bool bFromSweep, const FHitResult& Hit);
};
