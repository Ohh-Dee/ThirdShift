// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "ShiftHUDWidget.generated.h"

class UProgressBar;
class UTextBlock;

/**
 * Shows the power and the clock. It listens to the shift manager, so nothing has to update it.
 *
 * "BindWidget" connects each variable to the widget with exactly that name in the Widget
 * Blueprint. If a name is missing there, the Blueprint refuses to compile and tells you which one.
 */
UCLASS()
class THIRDSHIFT_API UShiftHUDWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|HUD", meta = (BindWidget))
	TObjectPtr<UProgressBar> PowerBar;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|HUD", meta = (BindWidget))
	TObjectPtr<UTextBlock> PowerText;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|HUD", meta = (BindWidget))
	TObjectPtr<UTextBlock> ClockText;

	/** Hidden while nothing suspects the player. "Optional": a Widget Blueprint may leave these out. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|HUD", meta = (BindWidgetOptional))
	TObjectPtr<UProgressBar> SuspicionBar;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|HUD", meta = (BindWidgetOptional))
	TObjectPtr<UTextBlock> SuspicionText;

	/** Which breakers are down. On screen while walking and while watching the cameras. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|HUD", meta = (BindWidgetOptional))
	TObjectPtr<UTextBlock> AlertText;

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeConstruct() override;
	virtual void NativeDestruct() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float DeltaTime) override;

private:
	int32 ShownBreakers = 0;
	FString ShownPlaces;
	float AlertAge = 0.f; // Seconds since the last breaker went down.

	UFUNCTION()
	void HandlePowerChanged(float Power, float MaxPower);

	UFUNCTION()
	void HandleSuspicionChanged(float Suspicion, float MaxSuspicion);

	UFUNCTION()
	void HandleDemiBossChanged(bool bHere);

	UFUNCTION()
	void HandleClockChanged(FText NewClockText);
};
