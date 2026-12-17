// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "MenuWidget.generated.h"

class UButton;
class UEditableTextBox;
class UTextBlock;
class UVerticalBox;

/**
 * Shared parts of our menus: a dark screen, a title, a column of buttons, and the mouse pointer.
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

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;

	/** Each menu adds its own lines and buttons here. */
	virtual void BuildMenu(UVerticalBox* Column) {}

	UTextBlock* AddLine(UVerticalBox* Column, FName Name, const FText& Text, float Size);
	UButton* AddButton(UVerticalBox* Column, FName Name, const FText& Label);

	/** How dark the screen behind the menu is. 0 = not at all, 1 = black. */
	float Darkness = 0.6f;
};

/** The first screen: start the night, perhaps with a seed, or quit. */
UCLASS()
class THIRDSHIFT_API UMainMenuWidget : public UMenuWidget
{
	GENERATED_BODY()

public:
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu", meta = (BindWidgetOptional))
	TObjectPtr<UButton> StartButton;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu", meta = (BindWidgetOptional))
	TObjectPtr<UEditableTextBox> SeedBox;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu", meta = (BindWidgetOptional))
	TObjectPtr<UButton> QuitButton;

	UMainMenuWidget(const FObjectInitializer& ObjectInitializer);

protected:
	virtual void BuildMenu(UVerticalBox* Column) override;
	virtual void NativeConstruct() override;

private:
	UFUNCTION()
	void HandleStart();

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
