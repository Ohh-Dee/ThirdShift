// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "ThirdShiftPlayerController.generated.h"

class UPauseMenuWidget;

/** The player behind the guard. It owns the pause menu, because that must also work while the game stands still. */
UCLASS()
class THIRDSHIFT_API AThirdShiftPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	AThirdShiftPlayerController();

	/** Use a Widget Blueprint child here, or leave the plain built-in menu. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Menu")
	TSubclassOf<UPauseMenuWidget> PauseMenuClass;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu")
	TObjectPtr<UPauseMenuWidget> PauseMenu;

	/** Stop or continue the game, with the menu. Does nothing once the night has ended. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Menu")
	void SetNightPaused(bool bPause);

protected:
	virtual void SetupInputComponent() override;

private:
	void HandlePauseKey();
};
