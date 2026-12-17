// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "EnemySpawner.generated.h"

class AShiftEnemy;

/**
 * Makes enemies appear at this spot: on a timer, when the player walks into a trigger, and more
 * of them during a blackout. Place it on the floor.
 */
UCLASS(Blueprintable)
class THIRDSHIFT_API AEnemySpawner : public AActor
{
	GENERATED_BODY()

public:
	AEnemySpawner();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Spawner")
	TSubclassOf<AShiftEnemy> EnemyClass;

	/** Never more living enemies from this spawner than this. The dead do not count. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Spawner", meta = (ClampMin = "0"))
	int32 MaxAlive = 2;

	// --- Timer ---

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Spawner")
	bool bSpawnOnTimer = true;

	/** Seconds between two tries. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Spawner", meta = (ClampMin = "0.1"))
	float SpawnInterval = 45.f;

	// --- Trigger ---

	/** Optional: a Trigger Box in the level. The first time the guard enters it, enemies appear here. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "ThirdShift|Spawner")
	TObjectPtr<AActor> Trigger;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Spawner", meta = (ClampMin = "1"))
	int32 TriggerCount = 1;

	// --- Blackout ---

	/** Added to MaxAlive when the power goes out. This many also appear right away. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Spawner", meta = (ClampMin = "0"))
	int32 PowerOutExtra = 2;

	/** The interval during a blackout. The timer then also runs if bSpawnOnTimer is off. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Spawner", meta = (ClampMin = "0.1"))
	float PowerOutInterval = 15.f;

	/** Nothing appears while the player is closer than this, in cm. Popping up in plain sight is not scary. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Spawner", meta = (ClampMin = "0"))
	float MinPlayerDistance = 700.f;

	/** Bosses can appear here too. Turn this off in lost places, or a boss may come where nobody is. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Spawner")
	bool bBossesComeHere = true;

	/** Off = a blackout changes nothing here. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Spawner")
	bool bReactsToBlackout = true;

	/** Take away every enemy that came from here. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Spawner")
	void RemoveEnemies();

	/** Try to spawn enemies now. Returns how many appeared. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Spawner")
	int32 SpawnEnemies(int32 Count);

	UFUNCTION(BlueprintPure, Category = "ThirdShift|Spawner")
	int32 GetAliveCount() const;

	/** The living enemies from this spawner. */
	TArray<AShiftEnemy*> GetAliveEnemies() const;

protected:
	virtual void BeginPlay() override;

private:
	void StartTimer(float Interval);
	void HandleTimer();
	bool IsPlayerTooClose() const;

	UFUNCTION()
	void HandleTrigger(AActor* OverlappedActor, AActor* OtherActor);

	UFUNCTION()
	void HandlePowerOut();

	TArray<TWeakObjectPtr<AShiftEnemy>> Spawned;
	FTimerHandle SpawnTimer;
};
