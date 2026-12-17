// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "InputCoreTypes.h"
#include "ThirdShiftSettings.generated.h"

class UInputAction;
class UInputMappingContext;

/**
 * The player's own settings: sound, mouse, field of view and their own keys. Saved in Saved/SaveGames/Settings.sav,
 * so they stay for the next night. Picture quality and window mode are kept by Unreal's own UGameUserSettings.
 *
 * Get() always gives the one copy. Change a value, then call Save() and Apply().
 */
UCLASS()
class THIRDSHIFT_API UThirdShiftSettings : public USaveGame
{
	GENERATED_BODY()

public:
	/** 0 = silent, 1 = full. */
	UPROPERTY(BlueprintReadWrite, Category = "ThirdShift|Settings")
	float Volume = 1.f;

	/** Multiplies the mouse and the right stick. */
	UPROPERTY(BlueprintReadWrite, Category = "ThirdShift|Settings")
	float LookSensitivity = 1.f;

	UPROPERTY(BlueprintReadWrite, Category = "ThirdShift|Settings")
	bool bInvertY = false;

	/** How wide the camera sees, in degrees, when not aiming. */
	UPROPERTY(BlueprintReadWrite, Category = "ThirdShift|Settings")
	float FieldOfView = 90.f;

	/** The player's own keys: "IA_Fire|LeftMouseButton" -> the key they chose instead. Only what they changed is in here. */
	UPROPERTY()
	TMap<FString, FKey> Keys;

	UFUNCTION(BlueprintPure, Category = "ThirdShift|Settings")
	static UThirdShiftSettings* Get();

	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Settings")
	void Save();

	/** Use the settings now: the sound, and the guard (keys, mouse, field of view). */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Settings", meta = (WorldContext = "WorldContextObject"))
	void Apply(const UObject* WorldContextObject);

	/** One line of a mapping context, as the player sees it in the settings. */
	static FString MappingId(const UInputAction* Action, const FKey& Original);

	FKey KeyFor(const UInputAction* Action, const FKey& Original) const;

	/**
	 * The keys of a mapping context with the player's own keys put in. A copy, so the asset (some are Oscar's) never changes.
	 * Gives the original back when nothing was changed.
	 */
	const UInputMappingContext* WithPlayerKeys(const UInputMappingContext* Source);

private:
	/** Copies made by WithPlayerKeys, so the same one is used again and can be removed again. */
	UPROPERTY(Transient)
	TMap<TObjectPtr<const UInputMappingContext>, TObjectPtr<UInputMappingContext>> Copies;
};
