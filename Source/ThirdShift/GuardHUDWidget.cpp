// Third Shift

#include "GuardHUDWidget.h"
#include "GuardCharacter.h"
#include "WidgetLayout.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"

#define LOCTEXT_NAMESPACE "GuardHUD"

TSharedRef<SWidget> UGuardHUDWidget::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>();
		WidgetTree->RootWidget = Canvas;
		// The word over the heart monitor: FINE, CAUTION or DANGER. The monitor itself is drawn in NativePaint.
		HealthText = WidgetLayout::AddText(WidgetTree, Canvas, TEXT("HealthText"), FVector2D(0, 1), FVector2D(MonitorPosition.X + 10.f, -(MonitorPosition.Y + MonitorSize.Y - 4.f)), 15);

		UTextBlock* Hint = WidgetLayout::AddText(WidgetTree, Canvas, TEXT("InteractHint"), FVector2D(0.5, 0.6), FVector2D::ZeroVector, 20);
		Hint->SetText(LOCTEXT("Hint", "[E]"));
		InteractHint = Hint;

		MessageText = WidgetLayout::AddText(WidgetTree, Canvas, TEXT("MessageText"), FVector2D(0.5, 1), FVector2D(0, -110), 20);
		MessageText->SetJustification(ETextJustify::Center);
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
	// After death it stays, with a flat line, once the screen has gone black.
	bShowMonitor = Guard && !Guard->IsAtDesk() && (!Guard->IsDead() || Guard->IsPastJumpScare());
	Show(HealthText, bShowMonitor);
	HurtFlash = Guard && !Guard->IsDead() ? Guard->GetHurtFlash() : 0.f;
	if (Guard)
	{
		UpdateMonitor(Guard->IsDead() ? 0.f : Guard->Health / FMath::Max(1.f, Guard->MaxHealth), DeltaTime);
	}

	if (MessageText)
	{
		const FText Message = bPlaying ? Guard->GetMessageText() : FText::GetEmpty();
		Show(MessageText, !Message.IsEmpty());
		MessageText->SetText(Message);
	}
	if (bShowMonitor && HealthText)
	{
		HealthText->SetText(bFlat ? FText::GetEmpty() : ShownHealth > 0.66f ? LOCTEXT("Fine", "FINE") : ShownHealth > 0.33f ? LOCTEXT("Caution", "CAUTION") : LOCTEXT("Danger", "DANGER"));
		HealthText->SetColorAndOpacity(FSlateColor(TraceColor));
	}
}

// One heartbeat as the monitor draws it: a small bump (P), a sharp spike down-up-down (Q, R, S) and a slow wave (T).
static float Heartbeat(float Phase)
{
	auto Bump = [Phase](float Center, float Width) { return FMath::Exp(-FMath::Square((Phase - Center) / Width)); };
	return 0.12f * Bump(0.18f, 0.035f) - 0.14f * Bump(0.30f, 0.010f) + 1.f * Bump(0.325f, 0.013f) - 0.30f * Bump(0.35f, 0.011f) + 0.22f * Bump(0.56f, 0.055f);
}

void UGuardHUDWidget::UpdateMonitor(float Health, float DeltaTime)
{
	constexpr int32 Samples = 180;     // Across the whole monitor.
	constexpr float SampleTime = 1.f / 60.f;
	if (Trace.Num() != Samples)
	{
		Trace.Init(0.f, Samples);
	}
	ShownHealth = FMath::FInterpTo(ShownHealth, Health, DeltaTime, 4.f);
	bFlat = Health <= 0.f;

	// Hurt = a faster, weaker and less regular heart.
	const float Beats = bFlat ? 0.f : FMath::Lerp(150.f, 68.f, ShownHealth) / 60.f;
	const float Strength = FMath::Lerp(0.6f, 1.f, ShownHealth);
	const FLinearColor Green(0.25f, 1.f, 0.35f), Yellow(1.f, 0.82f, 0.12f), Red(1.f, 0.1f, 0.06f);
	TraceColor = bFlat ? Red : ShownHealth > 0.66f ? Green : ShownHealth > 0.33f ? Yellow : Red;

	SampleLeft += DeltaTime;
	while (SampleLeft >= SampleTime)
	{
		SampleLeft -= SampleTime;
		HeartPhase = FMath::Fmod(HeartPhase + Beats * SampleTime, 1.f);
		const float Noise = (1.f - ShownHealth) * 0.05f * FMath::FRandRange(-1.f, 1.f);
		Trace.RemoveAt(0, EAllowShrinking::No);
		Trace.Add(bFlat ? 0.f : Heartbeat(HeartPhase) * Strength + Noise);
	}
}

int32 UGuardHUDWidget::NativePaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
	int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	LayerId = Super::NativePaint(Args, AllottedGeometry, MyCullingRect, OutDrawElements, LayerId, InWidgetStyle, bParentEnabled);
	if (HurtFlash > 0.f)
	{
		// After a hit: red that is strongest at the screen's edges and fades toward the middle, in thin strips.
		const FVector2D Size = AllottedGeometry.GetLocalSize();
		const FSlateBrush* Box = FCoreStyle::Get().GetBrush("GenericWhiteBox");
		constexpr int32 Strips = 16;
		const float Deep = Size.Y * 0.16f;
		for (int32 i = 0; i < Strips; ++i)
		{
			const float In = Deep * i / Strips, Thick = Deep / Strips;
			const FLinearColor Red(0.55f, 0.f, 0.f, HurtFlash * 0.22f * FMath::Square(1.f - float(i) / Strips));
			for (const FBox2D& Strip : { FBox2D(FVector2D(In, In), FVector2D(Size.X - In, In + Thick)), FBox2D(FVector2D(In, Size.Y - In - Thick), FVector2D(Size.X - In, Size.Y - In)),
										 FBox2D(FVector2D(In, In + Thick), FVector2D(In + Thick, Size.Y - In - Thick)), FBox2D(FVector2D(Size.X - In - Thick, In + Thick), FVector2D(Size.X - In, Size.Y - In - Thick)) })
			{
				FSlateDrawElement::MakeBox(OutDrawElements, LayerId, AllottedGeometry.ToPaintGeometry(Strip.GetSize(), FSlateLayoutTransform(Strip.Min)), Box, ESlateDrawEffect::None, Red);
			}
		}
		++LayerId;
	}
	if (!bShowMonitor || Trace.Num() < 2)
	{
		return LayerId;
	}

	// The HUD covers the whole screen. Its local size is already in 1080p pixels, thanks to the DPI scaling.
	const FVector2D Screen = AllottedGeometry.GetLocalSize();
	const FVector2D Corner(MonitorPosition.X, Screen.Y - MonitorPosition.Y - MonitorSize.Y);
	const FSlateBrush* White = FCoreStyle::Get().GetBrush("GenericWhiteBox");

	// A dark glass panel with a thin frame and a grid.
	FSlateDrawElement::MakeBox(OutDrawElements, LayerId, AllottedGeometry.ToPaintGeometry(MonitorSize, FSlateLayoutTransform(Corner)), White, ESlateDrawEffect::None, FLinearColor(0.f, 0.015f, 0.01f, 0.72f));
	TArray<FVector2D> Frame = { Corner, Corner + FVector2D(MonitorSize.X, 0.f), Corner + MonitorSize, Corner + FVector2D(0.f, MonitorSize.Y), Corner };
	FSlateDrawElement::MakeLines(OutDrawElements, LayerId + 1, AllottedGeometry.ToPaintGeometry(), Frame, ESlateDrawEffect::None, TraceColor * FLinearColor(1, 1, 1, 0.35f), true, 1.f);
	const FLinearColor Grid = TraceColor * FLinearColor(1, 1, 1, 0.08f);
	for (float X = 20.f; X < MonitorSize.X; X += 20.f)
	{
		FSlateDrawElement::MakeLines(OutDrawElements, LayerId + 1, AllottedGeometry.ToPaintGeometry(), { Corner + FVector2D(X, 1.f), Corner + FVector2D(X, MonitorSize.Y - 1.f) }, ESlateDrawEffect::None, Grid, false, 1.f);
	}
	for (float Y = 16.f; Y < MonitorSize.Y; Y += 16.f)
	{
		FSlateDrawElement::MakeLines(OutDrawElements, LayerId + 1, AllottedGeometry.ToPaintGeometry(), { Corner + FVector2D(1.f, Y), Corner + FVector2D(MonitorSize.X - 1.f, Y) }, ESlateDrawEffect::None, Grid, false, 1.f);
	}

	// The line: newest on the right. Older parts fade, like the glow on an old screen.
	const float Middle = Corner.Y + MonitorSize.Y * 0.62f;
	const float Tall = MonitorSize.Y * 0.48f;
	const int32 Pieces = 6;
	const int32 Per = (Trace.Num() - 1) / Pieces;
	for (int32 Piece = 0; Piece < Pieces; ++Piece)
	{
		TArray<FVector2D> Points;
		for (int32 i = Piece * Per; i <= FMath::Min((Piece + 1) * Per, Trace.Num() - 1); ++i)
		{
			Points.Add(FVector2D(Corner.X + 8.f + (MonitorSize.X - 16.f) * i / (Trace.Num() - 1), Middle - Trace[i] * Tall));
		}
		const float Fresh = 0.25f + 0.75f * (Piece + 1) / Pieces;
		FSlateDrawElement::MakeLines(OutDrawElements, LayerId + 2, AllottedGeometry.ToPaintGeometry(), Points, ESlateDrawEffect::None, TraceColor * FLinearColor(1, 1, 1, 0.25f * Fresh), true, 5.f);
		FSlateDrawElement::MakeLines(OutDrawElements, LayerId + 3, AllottedGeometry.ToPaintGeometry(), Points, ESlateDrawEffect::None, TraceColor * FLinearColor(1, 1, 1, Fresh), true, 2.f);
	}
	return LayerId + 4;
}

#undef LOCTEXT_NAMESPACE
