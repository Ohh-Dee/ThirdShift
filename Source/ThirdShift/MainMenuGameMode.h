// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "MainMenuGameMode.generated.h"

class UMainMenuWidget;

/** The rules of the menu level: no guard, only the main menu and one camera that looks at the scene. */
UCLASS()
class THIRDSHIFT_API AMainMenuGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AMainMenuGameMode();

	/** The level that starts with START SHIFT. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Menu")
	TSoftObjectPtr<UWorld> NightLevel;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Menu")
	TSubclassOf<UMainMenuWidget> MenuClass;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Menu")
	TObjectPtr<UMainMenuWidget> Menu;

	/** Seed 0 = a random night. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Menu")
	void StartNight(int32 Seed);

protected:
	virtual void BeginPlay() override;
};
