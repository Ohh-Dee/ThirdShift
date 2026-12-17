// Third Shift

#include "GuardHUDWidget.h"
#include "GuardCharacter.h"
#include "WidgetLayout.h"

#define LOCTEXT_NAMESPACE "GuardHUD"

TSharedRef<SWidget> UGuardHUDWidget::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>();
		WidgetTree->RootWidget = Canvas;
		HealthText = WidgetLayout::AddText(WidgetTree, Canvas, TEXT("HealthText"), FVector2D(0, 1), FVector2D(40, -36), 22);

		UTextBlock* Hint = WidgetLayout::AddText(WidgetTree, Canvas, TEXT("InteractHint"), FVector2D(0.5, 0.6), FVector2D::ZeroVector, 20);
		Hint->SetText(LOCTEXT("Hint", "[E]"));
		InteractHint = Hint;
	}
	return Super::RebuildWidget();
}

static void Show(UWidget* Widget, bool bVisible)
{
	if (Widget)
	{
		Widget->SetVisibility(bVisible ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Hidden);
	}
}

void UGuardHUDWidget::NativeTick(const FGeometry& MyGeometry, float DeltaTime)
{
	Super::NativeTick(MyGeometry, DeltaTime);

	const AGuardCharacter* Guard = Cast<AGuardCharacter>(GetOwningPlayerPawn());
	const bool bPlaying = Guard && !Guard->IsDead() && !Guard->IsAtDesk();

	Show(InteractHint, bPlaying && Guard->FindInteractable() != nullptr);
	Show(HealthText, bPlaying);

	if (bPlaying && HealthText)
	{
		HealthText->SetText(FText::Format(LOCTEXT("Health", "HEALTH {0}"), FMath::CeilToInt32(Guard->Health)));
	}
}

#undef LOCTEXT_NAMESPACE
