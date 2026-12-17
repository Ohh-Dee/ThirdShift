// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SecurityInteractable.h"
#include "AmmoBox.generated.h"

class USoundBase;

/** Fills the spare ammo of every gun, like BP_AmmoLocker. Can be used as often as you like. */
UCLASS(Blueprintable)
class THIRDSHIFT_API AAmmoBox : public AActor, public ISecurityInteractable
{
	GENERATED_BODY()

public:
	AAmmoBox();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|AmmoBox")
	float UseDistance = 200.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> RefillSound;

	// ISecurityInteractable
	virtual void Interact_Implementation(AActor* Interactor) override;
	virtual void StopInteract_Implementation(AActor* Interactor) override {}
	virtual bool CanInteract_Implementation(const AActor* Interactor) const override;
};
