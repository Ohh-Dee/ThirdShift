// Third Shift

#include "ShiftHUDWidget.h"
#include "Components/ProgressBar.h"
#include "ShiftManager.h"
#include "SuspicionComponent.h"
#include "WidgetLayout.h"

TSharedRef<SWidget> UShiftHUDWidget::RebuildWidget()
{
	// Only when used without a Widget Blueprint: power top left, clock top right.
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>();
		WidgetTree->RootWidget = Canvas;
		PowerText = WidgetLayout::AddText(WidgetTree, Canvas, TEXT("PowerText"), FVector2D(0, 0), FVector2D(32, 24), 18);
		ClockText = WidgetLayout::AddText(WidgetTree, Canvas, TEXT("ClockText"), FVector2D(1, 0), FVector2D(-32, 24), 28);
		PowerBar = WidgetTree->ConstructWidget<UProgressBar>(UProgressBar::StaticClass(), TEXT("PowerBar"));
		PowerBar->SetFillColorAndOpacity(FLinearColor(0.35f, 0.9f, 0.45f));
		UCanvasPanelSlot* BarSlot = WidgetLayout::Place(Canvas, PowerBar, FVector2D(0, 0), FVector2D(32, 58));
		BarSlot->SetAutoSize(false);
		BarSlot->SetSize(FVector2D(260, 14));

		SuspicionText = WidgetLayout::AddText(WidgetTree, Canvas, TEXT("SuspicionText"), FVector2D(0, 0), FVector2D(32, 88), 18);
		SuspicionBar = WidgetTree->ConstructWidget<UProgressBar>(UProgressBar::StaticClass(), TEXT("SuspicionBar"));
		SuspicionBar->SetFillColorAndOpacity(FLinearColor(1.f, 0.1f, 0.05f));
		UCanvasPanelSlot* SuspicionSlot = WidgetLayout::Place(Canvas, SuspicionBar, FVector2D(0, 0), FVector2D(32, 122));
		SuspicionSlot->SetAutoSize(false);
		SuspicionSlot->SetSize(FVector2D(260, 14));
	}
	return Super::RebuildWidget();
}

void UShiftHUDWidget::NativeConstruct()
{
	Super::NativeConstruct();

	if (AShiftManager* Manager = AShiftManager::GetShiftManager(this))
	{
		// "Unique" protects against listening twice if the widget is shown again.
		Manager->OnPowerChanged.AddUniqueDynamic(this, &UShiftHUDWidget::HandlePowerChanged);
		Manager->OnClockChanged.AddUniqueDynamic(this, &UShiftHUDWidget::HandleClockChanged);
		HandlePowerChanged(Manager->Power, Manager->MaxPower);
		HandleClockChanged(Manager->GetClockText());

		USuspicionComponent* Suspicion = Manager->Suspicion;
		Suspicion->OnSuspicionChanged.AddUniqueDynamic(this, &UShiftHUDWidget::HandleSuspicionChanged);
		Suspicion->OnDemiBossChanged.AddUniqueDynamic(this, &UShiftHUDWidget::HandleDemiBossChanged);
		HandleSuspicionChanged(Suspicion->Suspicion, Suspicion->MaxSuspicion);
		HandleDemiBossChanged(Suspicion->DemiBoss != nullptr);
	}
}

void UShiftHUDWidget::NativeDestruct()
{
	if (AShiftManager* Manager = AShiftManager::GetShiftManager(this))
	{
		Manager->OnPowerChanged.RemoveAll(this);
		Manager->OnClockChanged.RemoveAll(this);
		Manager->Suspicion->OnSuspicionChanged.RemoveAll(this);
		Manager->Suspicion->OnDemiBossChanged.RemoveAll(this);
	}
	Super::NativeDestruct();
}

void UShiftHUDWidget::HandlePowerChanged(float Power, float MaxPower)
{
	const float Fraction = MaxPower > 0.f ? Power / MaxPower : 0.f;
	if (PowerBar)
	{
		PowerBar->SetPercent(Fraction);
	}
	if (PowerText)
	{
		// Rounded up, so it never says 0% while there is still a little power left.
		PowerText->SetText(FText::Format(NSLOCTEXT("ShiftHUD", "Power", "POWER {0}%"), FText::AsNumber(FMath::CeilToInt32(Fraction * 100.f))));
	}
}

void UShiftHUDWidget::HandleSuspicionChanged(float Suspicion, float MaxSuspicion)
{
	const ESlateVisibility Shown = Suspicion > 0.f ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed;
	if (SuspicionBar)
	{
		SuspicionBar->SetPercent(MaxSuspicion > 0.f ? Suspicion / MaxSuspicion : 0.f);
		SuspicionBar->SetVisibility(Shown);
	}
	if (SuspicionText)
	{
		SuspicionText->SetVisibility(Shown);
	}
}

void UShiftHUDWidget::HandleDemiBossChanged(bool bHere)
{
	if (SuspicionText)
	{
		SuspicionText->SetText(bHere ? NSLOCTEXT("ShiftHUD", "Hunted", "IT KNOWS. CLOSE THE OFFICE DOORS") : NSLOCTEXT("ShiftHUD", "Suspicion", "SUSPICION"));
	}
}

void UShiftHUDWidget::HandleClockChanged(FText NewClockText)
{
	if (ClockText)
	{
		ClockText->SetText(NewClockText);
	}
}
