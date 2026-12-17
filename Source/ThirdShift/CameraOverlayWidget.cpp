// Third Shift

#include "CameraOverlayWidget.h"
#include "WidgetLayout.h"

TSharedRef<SWidget> UCameraOverlayWidget::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		bUsingBuiltInLayout = true;
		UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>();
		WidgetTree->RootWidget = Canvas;
		CameraNameText = WidgetLayout::AddText(WidgetTree, Canvas, TEXT("CameraNameText"), FVector2D(0, 1), FVector2D(40, -36), 24);
		RecText = WidgetLayout::AddText(WidgetTree, Canvas, TEXT("RecText"), FVector2D(1, 1), FVector2D(-40, -36), 24, FLinearColor(1.f, 0.1f, 0.1f));
		RecText->SetText(NSLOCTEXT("CameraOverlay", "Rec", "REC"));
	}
	return Super::RebuildWidget();
}

void UCameraOverlayWidget::SetCameraName(const FText& Name)
{
	if (CameraNameText)
	{
		CameraNameText->SetText(Name);
	}
}

void UCameraOverlayWidget::NativeTick(const FGeometry& MyGeometry, float DeltaTime)
{
	Super::NativeTick(MyGeometry, DeltaTime);

	if (bUsingBuiltInLayout && RecText)
	{
		// On for the first half of every second, off for the second half.
		const bool bOn = FMath::Frac(GetWorld()->GetTimeSeconds()) < 0.5;
		RecText->SetRenderOpacity(bOn ? 1.f : 0.f);
	}
}
