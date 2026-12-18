// Third Shift

#include "NightProgress.h"
#include "Kismet/GameplayStatics.h"

static const TCHAR* ProgressSlot = TEXT("Progress");

int32 UNightProgress::Load()
{
	const UNightProgress* Saved = Cast<UNightProgress>(UGameplayStatics::LoadGameFromSlot(ProgressSlot, 0));
	return FMath::Clamp(Saved ? Saved->Night : 1, 1, LastNight);
}

void UNightProgress::Store(int32 Night)
{
	UNightProgress* Saved = Cast<UNightProgress>(UGameplayStatics::CreateSaveGameObject(UNightProgress::StaticClass()));
	Saved->Night = FMath::Clamp(Night, 1, LastNight);
	UGameplayStatics::SaveGameToSlot(Saved, ProgressSlot, 0);
}
