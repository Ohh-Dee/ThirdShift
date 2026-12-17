// Third Shift

#pragma once

#if WITH_DEV_AUTOMATION_TESTS

#include "CoreMinimal.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/WorldSettings.h"

/** A small, empty game world that exists only during one test. */
class FTestWorld
{
public:
	FTestWorld()
	{
		// A game instance makes its own world, connected the same way as in the real game.
		GameInstance = NewObject<UGameInstance>(GEngine);
		GameInstance->AddToRoot(); // Keeps garbage collection away from it during the test.
		GameInstance->InitializeStandalone();
		World = GameInstance->GetWorld();

		// Unreal ignores damage in a world without a game mode, so use the plainest one there is.
		World->GetWorldSettings()->DefaultGameMode = AGameModeBase::StaticClass();
		World->SetGameMode(FURL());
		if (!World->GetAISystem())
		{
			World->CreateAISystem(); // Enemies cannot see or hear without it.
		}
		World->InitializeActorsForPlay(FURL());
	}

	~FTestWorld()
	{
		// End every actor first, as the engine does. Skipping this crashes a later garbage collection.
		World->EndPlay(EEndPlayReason::Quit);
		GameInstance->Shutdown();
		GEngine->DestroyWorldContext(World);
		World->DestroyWorld(false);
		GameInstance->RemoveFromRoot();
		CollectGarbage(GARBAGE_COLLECTION_KEEPFLAGS); // Clean up now, not halfway through the next test.
	}

	/** Spawn the actors first, then call this, as in a level that is loading. */
	void BeginPlay()
	{
		World->BeginPlay();
	}

	/** Let game time pass in small steps, like real frames. */
	void Advance(float Seconds, float Step = 0.05f)
	{
		for (float Passed = 0.f; Passed < Seconds - KINDA_SMALL_NUMBER; Passed += Step)
		{
			World->Tick(LEVELTICK_All, Step);
			++GFrameCounter; // Timers only run once per frame number.
		}
	}

	template <typename T>
	T* Spawn(const FVector& Location = FVector::ZeroVector)
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		return World->SpawnActor<T>(T::StaticClass(), FTransform(Location), Params);
	}

	UWorld* operator->() const { return World; }
	UWorld* Get() const { return World; }

private:
	UGameInstance* GameInstance = nullptr;
	UWorld* World = nullptr;
};

#endif
