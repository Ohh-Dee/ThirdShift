// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "GuardHUDWidget.generated.h"

class UTextBlock;

/** Health and the "E" hint. Reads everything from the guard. The ammo floats next to the gun, see AGuardCharacter. */
UCLASS()
class THIRDSHIFT_API UGuardHUDWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|HUD", meta = (BindWidgetOptional))
	TObjectPtr<UTextBlock> HealthText;

	/** Only visible when E would do something. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|HUD", meta = (BindWidgetOptional))
	TObjectPtr<UWidget> InteractHint;

	/** Notes and other short texts. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|HUD", meta = (BindWidgetOptional))
	TObjectPtr<UTextBlock> MessageText;

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float DeltaTime) override;
};
