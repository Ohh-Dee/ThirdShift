// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "ThirdShiftGameMode.generated.h"

UENUM(BlueprintType)
enum class ENightResult : uint8
{
	Playing,
	Won,
	Lost
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnNightEnded, ENightResult, Result);

/** The rules: survive until 6 AM to win, die to lose, and then start the night again. */
UCLASS()
class THIRDSHIFT_API AThirdShiftGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AThirdShiftGameMode();

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Game")
	ENightResult Result = ENightResult::Playing;

	/** Seconds between the end of the night and the new start. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Game", meta = (ClampMin = "0.1"))
	float RestartDelay = 6.f;

	/** Fires once, when the night is won or lost. */
	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Game")
	FOnNightEnded OnNightEnded;

	/** Load the current level again. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Game")
	void RestartNight();

protected:
	virtual void BeginPlay() override;
	virtual void SetPlayerDefaults(APawn* PlayerPawn) override;

private:
	void EndNight(ENightResult NewResult);

	UFUNCTION()
	void HandleShiftWon();

	UFUNCTION()
	void HandleGuardDied();
};
