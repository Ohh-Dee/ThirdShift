// Third Shift

#pragma once

#if WITH_DEV_AUTOMATION_TESTS

#include "CoreMinimal.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"

/** A small, empty game world that exists only during one test. */
class FTestWorld
{
public:
	FTestWorld()
	{
		World = UWorld::CreateWorld(EWorldType::Game, false);
		FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
		Context.SetCurrentWorld(World);
		World->InitializeActorsForPlay(FURL());
	}

	~FTestWorld()
	{
		// End every actor first, as the engine does. Skipping this crashes a later garbage collection.
		World->EndPlay(EEndPlayReason::Quit);
		GEngine->DestroyWorldContext(World);
		World->DestroyWorld(false);
		CollectGarbage(GARBAGE_COLLECTION_KEEPFLAGS); // Clean up now, not halfway through the next test.
	}

	/** Spawn the actors first, then call this, as in a level that is loading. */
	void BeginPlay()
	{
		World->BeginPlay();
		// Normally the game mode starts every actor. This world has none, so do it directly.
		World->GetWorldSettings()->NotifyBeginPlay();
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
	UWorld* World = nullptr;
};

#endif
