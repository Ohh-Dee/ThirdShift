// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SecurityInteractable.h"
#include "WallNote.generated.h"

/** A piece of paper on a wall. E shows its text at the bottom of the screen for a while. */
UCLASS(Blueprintable)
class THIRDSHIFT_API AWallNote : public AActor, public ISecurityInteractable
{
	GENERATED_BODY()

public:
	AWallNote();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Note", meta = (MultiLine = true))
	FText Text;

	/** Seconds on screen. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Note")
	float ShowTime = 9.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Note")
	float UseDistance = 200.f;

	// ISecurityInteractable
	virtual void Interact_Implementation(AActor* Interactor) override;
	virtual void StopInteract_Implementation(AActor* Interactor) override {}
	virtual bool CanInteract_Implementation(const AActor* Interactor) const override;
};
