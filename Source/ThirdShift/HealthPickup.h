// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SecurityInteractable.h"
#include "HealthPickup.generated.h"

class UStaticMeshComponent;
class USoundBase;

/**
 * Pills or a medkit: press E to heal. Only offered when he is hurt, so a pickup is never wasted.
 * Not every one is there each night (SpawnChance), and a used one comes back after RespawnTime.
 */
UCLASS(Blueprintable)
class THIRDSHIFT_API AHealthPickup : public AActor, public ISecurityInteractable
{
	GENERATED_BODY()

public:
	AHealthPickup();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Health")
	TObjectPtr<UStaticMeshComponent> Model;

	/** Health given back (the guard has 100). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Health", meta = (ClampMin = "1"))
	float HealAmount = 25.f;

	/** Chance that it is there at all when the night starts (1 = always). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Health", meta = (ClampMin = "0", ClampMax = "1"))
	float SpawnChance = 0.6f;

	/** Seconds until a used one is back. 0 = never. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Health", meta = (ClampMin = "0"))
	float RespawnTime = 150.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Health")
	float UseDistance = 200.f;

	/** The name in the message, e.g. PAINKILLERS or MEDKIT. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Health")
	FText ItemName = NSLOCTEXT("HealthPickup", "Pills", "PAINKILLERS");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> UseSound;

	UFUNCTION(BlueprintPure, Category = "ThirdShift|Health")
	bool IsAvailable() const { return bAvailable; }

	/** Shows or hides it (and turns its collision on or off). */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Health")
	void SetAvailable(bool bNewAvailable);

	// ISecurityInteractable
	virtual void Interact_Implementation(AActor* Interactor) override;
	virtual void StopInteract_Implementation(AActor* Interactor) override {}
	virtual bool CanInteract_Implementation(const AActor* Interactor) const override;

protected:
	virtual void BeginPlay() override;

private:
	void Respawn() { SetAvailable(true); }

	bool bAvailable = true;
	FTimerHandle RespawnTimer;
};
