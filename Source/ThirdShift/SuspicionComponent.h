// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Templates/SubclassOf.h"
#include "SuspicionComponent.generated.h"

class ASupervisor;
class USoundBase;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnSuspicionChanged, float, Suspicion, float, MaxSuspicion);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnDemiBossChanged, bool, bHere);

/**
 * How much the building has noticed the player. Part of the shift manager.
 *
 * Eye-carriers fill the meter by looking at the player. When it is full, the demi-boss comes and hunts until the
 * player sits behind closed doors in the safe room. The meter slowly empties while nothing is looking.
 */
UCLASS(ClassGroup = "ThirdShift", meta = (BlueprintSpawnableComponent))
class THIRDSHIFT_API USuspicionComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	USuspicionComponent();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Suspicion", meta = (ClampMin = "1"))
	float MaxSuspicion = 100.f;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Suspicion")
	float Suspicion = 0.f;

	/** Lost per second while nothing is looking. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Suspicion", meta = (ClampMin = "0"))
	float DecayPerSecond = 2.f;

	/** Seconds without being seen before the meter starts to empty. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Suspicion", meta = (ClampMin = "0"))
	float DecayDelay = 4.f;

	/** Who comes when the meter is full. Empty = nobody. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Suspicion")
	TSubclassOf<ASupervisor> DemiBossClass;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> DemiBossSound;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Suspicion")
	TObjectPtr<ASupervisor> DemiBoss;

	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Suspicion")
	FOnSuspicionChanged OnSuspicionChanged;

	/** True = the demi-boss came, false = it left. */
	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Suspicion")
	FOnDemiBossChanged OnDemiBossChanged;

	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Suspicion")
	void AddSuspicion(float Amount);

	/** Empty the meter and send the demi-boss away. The safe room calls this. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Suspicion")
	void CalmDown();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	void SetSuspicion(float NewSuspicion);

	float UnseenFor = 0.f;
};
