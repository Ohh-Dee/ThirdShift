// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "CameraOverlayWidget.generated.h"

class UTextBlock;

/** Drawn over the view while watching the cameras: the camera's name and a blinking REC. */
UCLASS()
class THIRDSHIFT_API UCameraOverlayWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|HUD", meta = (BindWidget))
	TObjectPtr<UTextBlock> CameraNameText;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|HUD", meta = (BindWidgetOptional))
	TObjectPtr<UTextBlock> RecText;

	/** The desk calls this each time the camera changes. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|HUD")
	void SetCameraName(const FText& Name);

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float DeltaTime) override;

private:
	/** True for the plain built-in layout. A Widget Blueprint has its own Blink animation. */
	bool bUsingBuiltInLayout = false;
};
