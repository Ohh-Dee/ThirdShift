// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShiftLight.generated.h"

class UAudioComponent;
class URectLightComponent;
class UStaticMeshComponent;

/** A fluorescent ceiling lamp. It can be switched off, and an old one flickers. The pivot touches the ceiling. */
UCLASS(Blueprintable)
class THIRDSHIFT_API AShiftLight : public AActor
{
	GENERATED_BODY()

public:
	AShiftLight();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Light")
	TObjectPtr<UStaticMeshComponent> Mesh;

	/** A light shaped like the lamp itself, which gives soft shadows. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Light")
	TObjectPtr<URectLightComponent> Light;

	/** The hum. Choose the sound here. It stops when the lamp has no power. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Light")
	TObjectPtr<UAudioComponent> Hum;

	/** An emergency lamp runs on a battery: off during the night, on during a blackout. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Light")
	bool bEmergency = false;

	/** A broken tube: every few seconds it flashes a few times. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Light")
	bool bFlickers = false;

	/** Shortest and longest pause between two bursts of flickering, in seconds. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Light", meta = (ClampMin = "0.1"))
	float FlickerPauseMin = 2.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Light", meta = (ClampMin = "0.1"))
	float FlickerPauseMax = 9.f;

	/** How bright the lamp itself looks. Does not change the light it gives. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Light")
	float LampGlow = 8.f;

	/** The power switch. Off means off: a lamp without power does not flicker either. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Light")
	void SetPowered(bool bNewPowered);

	UFUNCTION(BlueprintPure, Category = "ThirdShift|Light")
	bool IsPowered() const { return bPowered; }

	/** Lamps in a room that is hidden must be silent too. */
	virtual void SetActorHiddenInGame(bool bNewHidden) override;

protected:
	virtual void BeginPlay() override;

private:
	void Show(bool bOn);
	void FlickerStep();
	void UpdateHum();

	bool bPowered = true;
	bool bLit = true;
	int32 FlashesLeft = 0;
	FTimerHandle FlickerTimer;
};
