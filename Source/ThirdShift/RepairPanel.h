// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SecurityInteractable.h"
#include "RepairPanel.generated.h"

class UAudioComponent;
class AShiftRoom;
class USoundBase;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnPanelStateChanged, bool, bBroken);

/**
 * A power panel on the wall. The shift manager breaks it; a broken panel drains power faster.
 * Hold E to repair it. Letting go keeps the progress, so the player can fight and come back.
 *
 * Every light in the Blueprint child becomes a status light: green when working, red when broken.
 */
UCLASS(Blueprintable)
class THIRDSHIFT_API ARepairPanel : public AActor, public ISecurityInteractable
{
	GENERATED_BODY()

public:
	ARepairPanel();

	/** Seconds of holding E to repair it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Panel", meta = (ClampMin = "0.1"))
	float RepairTime = 3.f;

	/** The repair stops when the player is farther away than this, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Panel", meta = (ClampMin = "0"))
	float MaxRepairDistance = 250.f;

	/** Where it hangs, for the alert on the screen. For example "ARCHIVE (CAM 04)". */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Panel")
	FText PanelName;

	/** The door of the cabinet swings this far while the panel is broken. It is the component with the tag "Gate". */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Panel")
	float GateAngle = -115.f;

	/** The signature moment: finishing this repair changes that room. Leave empty for a normal panel. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "ThirdShift|Panel")
	TObjectPtr<AShiftRoom> ShiftRoomToTrigger;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Panel")
	FLinearColor WorkingColor = FLinearColor(0.1f, 1.f, 0.2f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Panel")
	FLinearColor BrokenColor = FLinearColor(1.f, 0.05f, 0.02f);

	/** The alarm when it breaks. Tells the player where to go. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> BreakSound;

	/** Played again and again while repairing. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> RepairBeep;

	/** Played when the repair is finished. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> RepairedSound;

	/** Crackles for as long as the panel is broken: the closer you are, the louder. How far it carries is set in the sound's attenuation. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Sound")
	TObjectPtr<UAudioComponent> Buzz;

	/** Seconds between two beeps. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound", meta = (ClampMin = "0.05"))
	float BeepInterval = 0.5f;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Panel")
	bool bIsBroken = false;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Panel")
	bool bIsRepairing = false;

	/** Seconds of repair done so far. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Panel")
	float RepairProgress = 0.f;

	/** Fires when the panel breaks (true) and when it is repaired (false). */
	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Panel")
	FOnPanelStateChanged OnPanelStateChanged;

	/** Break the panel. Does nothing if it is already broken. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Panel")
	void BreakPanel();

	/** Repair progress from 0 to 1, for a progress bar. */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|Panel")
	float GetRepairFraction() const { return FMath::Clamp(RepairProgress / RepairTime, 0.f, 1.f); }

	// ISecurityInteractable
	virtual void Interact_Implementation(AActor* Interactor) override;
	virtual void StopInteract_Implementation(AActor* Interactor) override;
	virtual bool CanInteract_Implementation(const AActor* Interactor) const override;

	virtual void Tick(float DeltaTime) override;

protected:
	virtual void BeginPlay() override;

private:
	void StopRepair();
	void FinishRepair();
	void UpdateStatusLights();
	void FlickerStep();

	FTimerHandle FlickerTimer;

	/** How bright each lamp is when it does not flicker, in the order of the components. */
	TArray<float> FullBrightness;

	/** How the cabinet door hangs when it is shut. */
	FRotator ShutGate = FRotator::ZeroRotator;

	/** Who is holding E. "Weak" means it empties itself if that actor is destroyed. */
	TWeakObjectPtr<AActor> Repairer;
};
