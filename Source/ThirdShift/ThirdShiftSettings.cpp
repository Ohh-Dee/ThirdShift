// Third Shift

#include "ThirdShiftSettings.h"
#include "AudioDevice.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GuardCharacter.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "Kismet/GameplayStatics.h"
#include "UObject/StrongObjectPtr.h"

static const TCHAR* SlotName = TEXT("Settings");

UThirdShiftSettings* UThirdShiftSettings::Get()
{
	// One copy for the whole game. It is loaded once, the first time something asks.
	static TStrongObjectPtr<UThirdShiftSettings> Loaded;
	if (!Loaded.IsValid())
	{
		UThirdShiftSettings* Found = Cast<UThirdShiftSettings>(UGameplayStatics::LoadGameFromSlot(SlotName, 0));
		Loaded.Reset(Found ? Found : NewObject<UThirdShiftSettings>());
	}
	return Loaded.Get();
}

void UThirdShiftSettings::Save()
{
	UGameplayStatics::SaveGameToSlot(this, SlotName, 0);
}

void UThirdShiftSettings::Apply(const UObject* WorldContextObject)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContextObject, EGetWorldErrorMode::ReturnNull) : nullptr;
	if (!World)
	{
		return;
	}
	if (FAudioDeviceHandle Audio = World->GetAudioDevice())
	{
		Audio->SetTransientPrimaryVolume(FMath::Clamp(Volume, 0.f, 1.f));
	}
	if (AGuardCharacter* Guard = Cast<AGuardCharacter>(UGameplayStatics::GetPlayerPawn(WorldContextObject, 0)))
	{
		Guard->ApplySettings();
	}
}

FString UThirdShiftSettings::MappingId(const UInputAction* Action, const FKey& Original)
{
	return FString::Printf(TEXT("%s|%s"), Action ? *Action->GetName() : TEXT("None"), *Original.GetFName().ToString());
}

FKey UThirdShiftSettings::KeyFor(const UInputAction* Action, const FKey& Original) const
{
	const FKey* Chosen = Keys.Find(MappingId(Action, Original));
	return Chosen ? *Chosen : Original;
}

const UInputMappingContext* UThirdShiftSettings::WithPlayerKeys(const UInputMappingContext* Source)
{
	if (!Source)
	{
		return nullptr;
	}
	bool bChanged = false;
	for (const FEnhancedActionKeyMapping& Mapping : Source->GetMappings())
	{
		bChanged |= KeyFor(Mapping.Action, Mapping.Key) != Mapping.Key;
	}
	if (!bChanged)
	{
		return Source;
	}
	// A fresh copy every time the keys change, with the same modifiers and triggers as the original line.
	UInputMappingContext* Copy = NewObject<UInputMappingContext>(this);
	for (const FEnhancedActionKeyMapping& Mapping : Source->GetMappings())
	{
		FEnhancedActionKeyMapping& Line = Copy->MapKey(Mapping.Action, KeyFor(Mapping.Action, Mapping.Key));
		Line.Modifiers = Mapping.Modifiers;
		Line.Triggers = Mapping.Triggers;
	}
	Copies.Add(Source, Copy);
	return Copy;
}
