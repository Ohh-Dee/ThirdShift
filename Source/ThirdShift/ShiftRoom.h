// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Math/RandomStream.h"
#include "ShiftRoom.generated.h"

class AGuardCharacter;
class ALostPlace;
class ARoomVariant;
class USoundBase;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnRoomShifted, int32, NewVariantIndex);

/**
 * The room that changes when you are not looking. Place one per changing room, and fill
 * Variants with the ARoomVariant actors that stand in that spot.
 */
UCLASS(Blueprintable)
class THIRDSHIFT_API AShiftRoom : public AActor
{
	GENERATED_BODY()

public:
	AShiftRoom();

	/** Every version of this room, placed in the level on top of each other. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "ThirdShift|Room")
	TArray<TObjectPtr<ARoomVariant>> Variants;

	/** Which entry of Variants is visible. The value set in the editor is the starting room. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Room", meta = (ClampMin = "0"))
	int32 CurrentVariantIndex = 0;

	/** Strange places the player can end up in instead of a changed room. May be empty. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "ThirdShift|Room")
	TArray<TObjectPtr<ALostPlace>> LostPlaces;

	/** How often a repair leads to a lost place. 0 = never, 1 = always. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Room", meta = (ClampMin = "0", ClampMax = "1"))
	float LostChance = 0.5f;

	/** The rumble while the room changes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> ShiftSound;

	/** A thud shortly after: somewhere, a door was not there before. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> DoorSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound", meta = (ClampMin = "0.01"))
	float DoorSoundDelay = 1.8f;

	/** Fires after the room has changed. */
	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Room")
	FOnRoomShifted OnRoomShifted;

	/** Make exactly one version visible and solid. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Room")
	void ShowVariant(int32 Index);

	/** Change to a random version that is never the current one. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Room")
	void ShiftToRandom();

	/** The panel calls this after a repair: change the room, and sometimes take the player somewhere else. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Room")
	void ShiftAround(AGuardCharacter* Guard, const FTransform& Panel);

	/** The shift manager calls this, so the same seed always gives the same order of rooms. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Room")
	void InitializeSeed(int32 Seed);

protected:
	virtual void BeginPlay() override;

private:
	/** Ask the navigation system to look at this room again after its walls moved. */
	void RebuildNavigation() const;

	void PlayDoorSound();

	FTimerHandle DoorSoundTimer;

	FRandomStream Stream;
	bool bSeeded = false;
};
