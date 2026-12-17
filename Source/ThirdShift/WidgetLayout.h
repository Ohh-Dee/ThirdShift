// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/TextBlock.h"

/**
 * Small helpers for the plain built-in layouts. Our widgets use these only when no Widget
 * Blueprint provides a nicer layout, so the game is always playable.
 */
namespace WidgetLayout
{
	/**
	 * Put a widget on the canvas. Anchor is a spot on the screen (0,0 = top left, 1,1 = bottom right).
	 * The widget lines up with that spot the same way, so it stays on screen in every corner.
	 */
	inline UCanvasPanelSlot* Place(UCanvasPanel* Canvas, UWidget* Widget, const FVector2D& Anchor, const FVector2D& Offset)
	{
		UCanvasPanelSlot* Slot = Canvas->AddChildToCanvas(Widget);
		Slot->SetAnchors(FAnchors(Anchor.X, Anchor.Y));
		Slot->SetAlignment(Anchor);
		Slot->SetPosition(Offset);
		Slot->SetAutoSize(true);
		return Slot;
	}

	inline UTextBlock* AddText(UWidgetTree* Tree, UCanvasPanel* Canvas, FName Name, const FVector2D& Anchor, const FVector2D& Offset, float Size, const FLinearColor& Color = FLinearColor::White)
	{
		UTextBlock* Text = Tree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), Name);
		FSlateFontInfo Font = Text->GetFont();
		Font.Size = Size;
		Text->SetFont(Font);
		Text->SetColorAndOpacity(FSlateColor(Color));
		Text->SetShadowOffset(FVector2D(1.f, 1.f));
		Text->SetShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.8f));
		Place(Canvas, Text, Anchor, Offset);
		return Text;
	}
}
