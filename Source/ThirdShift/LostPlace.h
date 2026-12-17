// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "LostPlace.generated.h"

class AEnemySpawner;
class AExitDoor;
class AGuardCharacter;
class ARoomVariant;
class ASupervisor;
class USoundBase;

/**
 * A large strange place, such as a forest, far away from the building in the same level.
 *
 * The player gets here by repairing the panel in the shift room. An exact copy of that panel hangs here, the room around
 * it is copied too, and the player is moved to the same spot in front of the copy. So nothing seems to happen, until
 * they look through the door: there is no corridor any more, but a forest. Then the hunt starts.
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

	// --- The chase ---

	/** Comes after a while, from the spawner that is farthest away. Empty = no boss. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|LostPlace")
	TSubclassOf<ASupervisor> BossClass;

	/** Seconds until the boss comes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|LostPlace", meta = (ClampMin = "0.1"))
	float BossDelay = 20.f;

	/** Every so many seconds all enemies here walk to where the player is at that moment. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|LostPlace", meta = (ClampMin = "0.5"))
	float HuntInterval = 6.f;

	/** Slow enemies, such as zombies, walk this many times faster here. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|LostPlace", meta = (ClampMin = "1"))
	float HurryFactor = 2.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> BossSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> LeaveSound;

	/** The copy of the room the player came from. It stands here only during a visit. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|LostPlace")
	TObjectPtr<ARoomVariant> RoomCopy;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|LostPlace")
	TObjectPtr<ASupervisor> Boss;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|LostPlace")
	TObjectPtr<AGuardCharacter> Visitor;

	/**
	 * Move the guard from in front of one panel to the same spot in front of our copy. Random picks the exit.
	 * Room is the room they stand in: it is copied too, so only the world behind its door is different.
	 */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|LostPlace")
	void Enter(AGuardCharacter* Guard, const FTransform& FromPanel, int32 Random, const ARoomVariant* Room = nullptr);

	UFUNCTION(BlueprintCallable, Category = "ThirdShift|LostPlace")
	void Leave();

private:
	void CopyRoom(const ARoomVariant* Room, const FTransform& FromPanel);
	void Hunt();
	void BringBoss();

	FTimerHandle HuntTimer;
	FTimerHandle BossTimer;
};
