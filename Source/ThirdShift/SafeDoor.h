// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SecurityInteractable.h"
#include "SafeDoor.generated.h"

class UBoxComponent;
class USoundBase;
class UStaticMeshComponent;

/**
 * A heavy door that slides down when the player presses its button. Closed doors keep everything out, but they
 * cost power every second (see DoorDrain in AShiftManager). Without power they slide open and stay open.
 *
 * The pivot is on the floor in the middle of the doorway. The button is on the +X side: turn that side to the safe room.
 */
UCLASS(Blueprintable)
class THIRDSHIFT_API ASafeDoor : public AActor, public ISecurityInteractable
{
	GENERATED_BODY()

public:
	ASafeDoor();

	/** The part that moves. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Door")
	TObjectPtr<UStaticMeshComponent> Slab;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Door")
	TObjectPtr<UStaticMeshComponent> Button;

	/** The door waits while someone stands in here, so it never crushes anybody. Enemies can block it this way. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Door")
	TObjectPtr<UBoxComponent> Doorway;

	/** How far the slab goes up, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Door")
	float OpenHeight = 212.f;

	/** Seconds to open: the motor lifts the heavy slab, slowly at first. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Door", meta = (ClampMin = "0.05"))
	float MoveTime = 0.8f;

	/** Seconds to close: the brake lets go and the slab falls, faster and faster, then slams and bounces a little. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Door", meta = (ClampMin = "0.05"))
	float CloseTime = 0.28f;

	/** How high the slab bounces after the slam, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Door")
	float SlamBounce = 3.f;

	/** How close the player must be to use it, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Door")
	float UseDistance = 250.f;

	/** Played when it starts to open (the motor). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> MoveSound;

	/** Played when it starts to close (the brake lets go). Empty = MoveSound. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> CloseSound;

	/** Played when the slab hits the floor. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> SlamSound;

	/** True from the moment the button is pressed. From then on it costs power. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Door")
	bool bClosed = false;

	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Door")
	void SetClosed(bool bNewClosed);

	/** Nothing can get through any more. */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|Door")
	bool IsShut() const { return Shut >= 1.f; }

	/** Is this character standing in the opening of any safe door? */
	static bool IsInAnyDoorway(const AActor* Actor);

	// ISecurityInteractable
	virtual void Interact_Implementation(AActor* Interactor) override;
	virtual void StopInteract_Implementation(AActor* Interactor) override {}
	virtual bool CanInteract_Implementation(const AActor* Interactor) const override;

	virtual void Tick(float DeltaTime) override;

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION()
	void HandlePowerOut();

	bool IsBlocked() const;
	void UpdateButton();

	float Shut = 0.f; // 0 = open, 1 = closed.
	float FallSpeed = 0.f;  // While closing: how fast it falls, in "Shut" per second.
	float BounceLeft = 0.f; // Seconds of bounce left after the slam.
};
