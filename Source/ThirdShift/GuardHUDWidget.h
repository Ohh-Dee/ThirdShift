// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "GuardHUDWidget.generated.h"

class UTextBlock;

/** Ammo, health, the aiming dot and the "E" hint. Reads everything from the guard. */
UCLASS()
class THIRDSHIFT_API UGuardHUDWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|HUD", meta = (BindWidget))
	TObjectPtr<UTextBlock> AmmoText;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|HUD", meta = (BindWidgetOptional))
	TObjectPtr<UTextBlock> HealthText;

	/** Only visible while aiming. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|HUD", meta = (BindWidgetOptional))
	TObjectPtr<UWidget> Crosshair;

	/** Only visible when E would do something. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|HUD", meta = (BindWidgetOptional))
	TObjectPtr<UWidget> InteractHint;

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float DeltaTime) override;
};
