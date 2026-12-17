// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SafeRoom.generated.h"

class AGuardCharacter;
class ASafeDoor;
class UBoxComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnSafeChanged, bool, bSafe);

/**
 * The one place where the player can hide. Scale the box over the room.
 *
 * When the player is inside, every door is shut and no enemy is locked in with them, a short countdown starts.
 * After it, every enemy forgets the player and walks away, and the suspicion drops to zero.
 */
UCLASS(Blueprintable)
class THIRDSHIFT_API ASafeRoom : public AActor
{
	GENERATED_BODY()

public:
	ASafeRoom();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|SafeRoom")
	TObjectPtr<UBoxComponent> Area;

	/** The doors of this room. Leave empty to use every safe door in the level. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "ThirdShift|SafeRoom")
	TArray<TObjectPtr<ASafeDoor>> Doors;

	/** Seconds behind closed doors until the enemies give up. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|SafeRoom", meta = (ClampMin = "0"))
	float CalmTime = 5.f;

	/** True once the enemies have given up. Stays true until a door opens. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|SafeRoom")
	bool bSafe = false;

	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|SafeRoom")
	FOnSafeChanged OnSafeChanged;

	/** The player is inside and nothing can reach them right now. */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|SafeRoom")
	bool IsLocked() const;

	/** Is the player locked in a safe room somewhere in this level? */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|SafeRoom", meta = (WorldContext = "WorldContextObject"))
	static bool IsPlayerLockedIn(const UObject* WorldContextObject);

	virtual void Tick(float DeltaTime) override;

protected:
	virtual void BeginPlay() override;

private:
	void CalmEnemies() const;

	float LockedFor = 0.f;
};
