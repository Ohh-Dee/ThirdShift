// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "ThirdShiftGameMode.generated.h"

class UEndScreenWidget;

UENUM(BlueprintType)
enum class ENightResult : uint8
{
	Playing,
	Won,
	Lost
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnNightEnded, ENightResult, Result);

/** The rules: survive until 6 AM to win, die to lose. Then the end screen offers another night. */
UCLASS()
class THIRDSHIFT_API AThirdShiftGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AThirdShiftGameMode();

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Game")
	ENightResult Result = ENightResult::Playing;

	/** Seconds between the end of the night (or of the jump scare) and the lose screen. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Game", meta = (ClampMin = "0.1"))
	float EndScreenDelay = 2.5f;

	/** At 6 AM the screen fades to black in this many seconds... */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Game", meta = (ClampMin = "0"))
	float WinFadeTime = 1.5f;

	/** ...stays black and quiet for this long, and then "6 AM, YOU WON" appears. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Game", meta = (ClampMin = "0"))
	float WinBlackTime = 2.f;

	/** Use a Widget Blueprint child here, or leave the plain built-in screen. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Menu")
	TSubclassOf<UEndScreenWidget> EndScreenClass;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu")
	TObjectPtr<UEndScreenWidget> EndScreen;

	/** The level with the main menu. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Menu")
	TSoftObjectPtr<UWorld> MainMenuLevel;

	/** Fires once, when the night is won or lost. */
	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Game")
	FOnNightEnded OnNightEnded;

	/** Load the current level again, with the same seed or with a new random one. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Game")
	void RestartNight(bool bSameSeed = false);

	/** The number of the night being played (1 to 7), or 0 without a shift manager. */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|Night")
	int32 GetNight() const;

	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Game")
	void OpenMainMenu();

protected:
	virtual void BeginPlay() override;
	virtual void SetPlayerDefaults(APawn* PlayerPawn) override;

private:
	void EndNight(ENightResult NewResult);
	void ShowEndScreen();
	void GiveControlsBack() const;

	UFUNCTION()
	void HandleShiftWon();

	UFUNCTION()
	void HandleGuardDied();
};
