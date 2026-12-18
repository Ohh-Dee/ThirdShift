// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "NightProgress.generated.h"

/**
 * Which night you are on (9.12): 1 to 7. Saved in Saved/SaveGames/Progress.sav. Surviving until 6 AM moves you on to the
 * next night; dying lets you try the same night again. After night 7 the week is over and it starts again at night 1.
 */
UCLASS()
class THIRDSHIFT_API UNightProgress : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY()
	int32 Night = 1;

	static constexpr int32 LastNight = 7;

	/** The night to play next. */
	static int32 Load();
	static void Store(int32 Night);
};
