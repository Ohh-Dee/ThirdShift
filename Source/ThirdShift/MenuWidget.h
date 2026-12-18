// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "MenuWidget.generated.h"

class UButton;
class UEditableTextBox;
class UInputMappingContext;
class UScrollBox;
class USlider;
class UTextBlock;
class UVerticalBox;
class USettingsMenuWidget;

/**
 * Shared parts of our menus: a dark screen, a big title, and a column of words you click. No boxes: the word you point at
 * (with the mouse or a controller) lights up and moves a little to the right, with a red mark in front of it.
 *
 * Like the HUD, each menu builds a plain layout by itself. For a nicer one, make a Widget Blueprint child
 * and give its widgets the same names as the variables. "Optional" means a missing one is not an error.
 */
UCLASS(Abstract)
class THIRDSHIFT_API UMenuWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	UMenuWidget(const FObjectInitializer& ObjectInitializer);

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu", meta = (BindWidgetOptional))
	TObjectPtr<UTextBlock> TitleText;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu", meta = (BindWidgetOptional))
	TObjectPtr<UTextBlock> InfoText;

	/** Show the menu and give it the mouse and keyboard. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Menu")
	void Open();

	/** Remove the menu and give the controls back to the game. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Menu")
	void Close();

	/** Give this menu the keyboard and controller again, after a menu on top of it closed. */
	void TakeFocus();

	/** Open the settings on top of this menu. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Menu")
	void OpenSettings();

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float DeltaTime) override;

	/** Each menu adds its own lines and buttons here. */
	virtual void BuildMenu(UVerticalBox* Column) {}

	UTextBlock* AddLine(UVerticalBox* Column, FName Name, const FText& Text, float Size);
	UButton* AddButton(UVerticalBox* Column, FName Name, const FText& Label, float Size = 30.f);

	/** A word you click, for a row of the settings: no space under it and not as big. Its text is the second value. */
	UButton* MakeButton(FName Name, const FText& Label, float Size, UTextBlock*& OutText);

	/** How dark the screen behind the menu is. 0 = not at all, 1 = black. */
	float Darkness = 0.6f;

	/** Each button with its words, its red mark and how lit it is (0 to 1). */
	struct FLitButton
	{
		TWeakObjectPtr<UButton> Button;
		TWeakObjectPtr<UTextBlock> Text;
		TWeakObjectPtr<UTextBlock> Mark;
		float Light = 0.f;
	};
	TArray<FLitButton> LitButtons;

	/** Change the words on a button made by MakeButton. */
	void SetButtonText(const UButton* Button, const FText& Text);

	UPROPERTY(Transient)
	TObjectPtr<USettingsMenuWidget> Settings;
};

/** The first screen: start the night, perhaps with a seed, or quit. */
UCLASS()
class THIRDSHIFT_API UMainMenuWidget : public UMenuWidget
{
	GENERATED_BODY()

public:
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu", meta = (BindWidgetOptional))
	TObjectPtr<UButton> StartButton;

	/** Only from night 2 on: start the week again at night 1. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu", meta = (BindWidgetOptional))
	TObjectPtr<UButton> FirstNightButton;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu", meta = (BindWidgetOptional))
	TObjectPtr<UEditableTextBox> SeedBox;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu", meta = (BindWidgetOptional))
	TObjectPtr<UButton> QuitButton;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu", meta = (BindWidgetOptional))
	TObjectPtr<UButton> SettingsButton;

	UMainMenuWidget(const FObjectInitializer& ObjectInitializer);

protected:
	virtual void BuildMenu(UVerticalBox* Column) override;
	virtual void NativeConstruct() override;

private:
	UFUNCTION()
	void HandleStart();

	UFUNCTION()
	void HandleFirstNight();

	UFUNCTION()
	void HandleQuit();
};

/** Escape or P during the night. Shows the seed, so a good night can be shared. */
UCLASS()
class THIRDSHIFT_API UPauseMenuWidget : public UMenuWidget
{
	GENERATED_BODY()

public:
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu", meta = (BindWidgetOptional))
	TObjectPtr<UButton> ResumeButton;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu", meta = (BindWidgetOptional))
	TObjectPtr<UButton> RestartButton;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu", meta = (BindWidgetOptional))
	TObjectPtr<UButton> SettingsButton;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu", meta = (BindWidgetOptional))
	TObjectPtr<UButton> MainMenuButton;

protected:
	virtual void BuildMenu(UVerticalBox* Column) override;
	virtual void NativeConstruct() override;
	virtual FReply NativeOnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event) override;

private:
	UFUNCTION()
	void HandleResume();

	UFUNCTION()
	void HandleRestart();

	UFUNCTION()
	void HandleMainMenu();
};

/** The end of the night. One widget for both the win screen and the lose screen. */
UCLASS()
class THIRDSHIFT_API UEndScreenWidget : public UMenuWidget
{
	GENERATED_BODY()

public:
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu", meta = (BindWidgetOptional))
	TObjectPtr<UButton> PlayAgainButton;

	/** Play exactly the same night once more. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu", meta = (BindWidgetOptional))
	TObjectPtr<UButton> SameNightButton;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu", meta = (BindWidgetOptional))
	TObjectPtr<UButton> MainMenuButton;

	/** "YOU WON" or nothing. It appears a moment after the title. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu", meta = (BindWidgetOptional))
	TObjectPtr<UTextBlock> ResultText;

	UEndScreenWidget(const FObjectInitializer& ObjectInitializer);

protected:
	virtual void BuildMenu(UVerticalBox* Column) override;
	virtual void NativeConstruct() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float DeltaTime) override;

	/** Seconds since it opened. The parts fade in one after the other. */
	float Age = 0.f;

private:
	UFUNCTION()
	void HandlePlayAgain();

	UFUNCTION()
	void HandleSameNight();

	UFUNCTION()
	void HandleMainMenu();
};

/** Calls the settings menu back with the number of the key line that was clicked. A button cannot say which one it is. */
UCLASS()
class UKeyLineClick : public UObject
{
	GENERATED_BODY()

public:
	TWeakObjectPtr<USettingsMenuWidget> Menu;
	int32 Line = 0;

	UFUNCTION()
	void Clicked();
};

/**
 * Settings: sound, look speed, field of view, invert, picture quality, window, and your own keys. Opened from the main menu
 * and the pause menu. Everything is used at once and saved (see UThirdShiftSettings).
 */
UCLASS()
class THIRDSHIFT_API USettingsMenuWidget : public UMenuWidget
{
	GENERATED_BODY()

public:
	USettingsMenuWidget(const FObjectInitializer& ObjectInitializer);

	/** The menu to go back to. */
	TWeakObjectPtr<UMenuWidget> Previous;

	/** The keys you can change are the ones in these contexts. Gamepad buttons stay as they are. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Menu")
	TArray<TSoftObjectPtr<UInputMappingContext>> RemapContexts;

	/** Wait for the next key for this line. */
	void StartListening(int32 Line);

	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Menu")
	void GoBack();

protected:
	virtual void BuildMenu(UVerticalBox* Column) override;
	virtual FReply NativeOnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event) override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event) override;

private:
	void AddSlider(UVerticalBox* List, const FText& Label, float Min, float Max, float Value, TFunction<void(float)> Changed, TFunction<FText(float)> Show);
	UTextBlock* AddChoice(UVerticalBox* List, const FText& Label, FName Handler);
	void Refresh();
	void SetKey(const FKey& Key);

	UFUNCTION()
	void HandleSlider(float Value);

	UFUNCTION()
	void HandleInvert();

	UFUNCTION()
	void HandleQuality();

	UFUNCTION()
	void HandleWindow();

	UFUNCTION()
	void HandleResetKeys();

	struct FSliderLine
	{
		TWeakObjectPtr<USlider> Slider;
		TWeakObjectPtr<UTextBlock> Value;
		TFunction<void(float)> Changed;
		TFunction<FText(float)> Show;
	};
	TArray<FSliderLine> Sliders;

	struct FKeyLine
	{
		const class UInputAction* Action = nullptr;
		FKey Original;
		TWeakObjectPtr<UTextBlock> Text;
	};
	TArray<FKeyLine> KeyLines;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UKeyLineClick>> Clicks;

	TWeakObjectPtr<UTextBlock> InvertText;
	TWeakObjectPtr<UTextBlock> QualityText;
	TWeakObjectPtr<UTextBlock> WindowText;
	int32 Listening = INDEX_NONE;
};
