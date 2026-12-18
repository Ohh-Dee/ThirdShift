// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "GuardHUDWidget.generated.h"

class UTextBlock;

/** Health (a heart monitor, like in Resident Evil) and the "E" hint. Reads everything from the guard. The ammo floats next to the gun, see AGuardCharacter. */
UCLASS()
class THIRDSHIFT_API UGuardHUDWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|HUD", meta = (BindWidgetOptional))
	TObjectPtr<UTextBlock> HealthText;

	/** Where the heart monitor stands, from the bottom left corner, and how big it is, in pixels on a 1080p screen. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|HUD")
	FVector2D MonitorPosition = FVector2D(36.f, 36.f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|HUD")
	FVector2D MonitorSize = FVector2D(300.f, 96.f);

	/** Only visible when E would do something. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|HUD", meta = (BindWidgetOptional))
	TObjectPtr<UWidget> InteractHint;

	/** Notes and other short texts. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|HUD", meta = (BindWidgetOptional))
	TObjectPtr<UTextBlock> MessageText;

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float DeltaTime) override;
	virtual int32 NativePaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
		int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

private:
	void UpdateMonitor(float Health, float DeltaTime);

	/** The height of the line, one value per sample, oldest first. */
	TArray<float> Trace;
	float HeartPhase = 0.f;     // 0 to 1 through one beat.
	float SampleLeft = 0.f;
	float ShownHealth = 1.f;    // 0 to 1, follows the real value smoothly.
	bool bShowMonitor = false;
	bool bFlat = false;
	float HurtFlash = 0.f;     // Copied from the guard each frame, for NativePaint.
	FLinearColor TraceColor = FLinearColor::Green;
};
