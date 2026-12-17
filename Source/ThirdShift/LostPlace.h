// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "LostPlace.generated.h"

class AEnemySpawner;
class AExitDoor;
class AGuardCharacter;
class USoundBase;

/**
 * A large strange place, such as a forest, far away from the building in the same level.
 *
 * The player gets here by repairing the panel in the shift room. An exact copy of that panel hangs here, and the
 * player is moved to the same spot in front of the copy. So nothing seems to happen, until they turn around.
 * The way back is the door with the red EXIT sign. It stands at one of several spots, picked at random.
 *
 * Put this actor exactly where the copy of the panel hangs, with the same direction.
 */
UCLASS(Blueprintable)
class THIRDSHIFT_API ALostPlace : public AActor
{
	GENERATED_BODY()

public:
	ALostPlace();

	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "ThirdShift|LostPlace")
	TObjectPtr<AExitDoor> ExitDoor;

	/** Where the exit door can stand. Any actor works, such as a Target Point. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "ThirdShift|LostPlace")
	TArray<TObjectPtr<AActor>> ExitSpots;

	/** Where the player comes out, back in the building. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "ThirdShift|LostPlace")
	TObjectPtr<AActor> ReturnPoint;

	/** These wake up when the player arrives. Their enemies disappear when the player leaves. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "ThirdShift|LostPlace")
	TArray<TObjectPtr<AEnemySpawner>> Spawners;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> LeaveSound;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|LostPlace")
	TObjectPtr<AGuardCharacter> Visitor;

	/** Move the guard from in front of one panel to the same spot in front of our copy. Random picks the exit. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|LostPlace")
	void Enter(AGuardCharacter* Guard, const FTransform& FromPanel, int32 Random);

	UFUNCTION(BlueprintCallable, Category = "ThirdShift|LostPlace")
	void Leave();
};
