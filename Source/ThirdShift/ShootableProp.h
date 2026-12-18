// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShootableProp.generated.h"

class UPointLightComponent;
class USoundBase;
class UStaticMesh;
class UStaticMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FOnPropBroken);

/**
 * Something that breaks when you shoot it (9.9). A computer screen bursts with sparks, a window shatters into shards that
 * fall to the floor. Child Blueprints: BP_NightComputer and BP_NightWindowPane.
 */
UCLASS()
class THIRDSHIFT_API AShootableProp : public AActor
{
	GENERATED_BODY()

public:
	AShootableProp();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Prop")
	TObjectPtr<UStaticMeshComponent> Mesh;

	/** A short flash of sparks when it breaks. Off until then. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Prop")
	TObjectPtr<UPointLightComponent> Spark;

	/** How much damage it takes. The pistol does 2 a shot, a shotgun pellet 1. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Prop")
	float Health = 1.f;

	/** The model once it is broken. Empty = it disappears. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Prop")
	TObjectPtr<UStaticMesh> BrokenMesh;

	/** Pieces that fly off and fall (glass shards). One of these is picked for each piece. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Prop")
	TArray<TObjectPtr<UStaticMesh>> ShardMeshes;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Prop")
	int32 ShardCount = 14;

	/** Seconds the pieces lie on the floor before they are cleaned up. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Prop")
	float ShardLife = 8.f;

	/** Seconds of sparks. 0 = none (glass). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Prop")
	float SparkTime = 0.f;

	/** True: after breaking it still blocks people and monsters (a window frame you cannot climb through), but not bullets or eyes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Prop")
	bool bStillBlocksPawns = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> BreakSound;

	/** How far away monsters hear it break, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Prop")
	float NoiseRange = 1500.f;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Prop")
	bool bBroken = false;

	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Prop")
	FOnPropBroken OnBroken;

	/** Break it now. Direction = which way the pieces fly (the way the bullet went). */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Prop")
	void Break(FVector Direction = FVector::ZeroVector);

	virtual float TakeDamage(float DamageAmount, const FDamageEvent& DamageEvent, AController* EventInstigator, AActor* DamageCauser) override;
	virtual void Tick(float DeltaTime) override;

private:
	void Shatter(const FVector& Direction);
	void ClearShards();

	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Shards;

	float SparkLeft = 0.f;
	FTimerHandle ShardTimer;
};
