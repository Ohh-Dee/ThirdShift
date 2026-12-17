// Third Shift

#include "LostPlace.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SceneComponent.h"
#include "EnemySpawner.h"
#include "ExitDoor.h"
#include "GuardCharacter.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "ThirdShift.h"

ALostPlace::ALostPlace()
{
	PrimaryActorTick.bCanEverTick = false;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

/** Move the guard and turn the view with the body. */
static void Put(AGuardCharacter* Guard, const FVector& Location, float BodyYaw, float ViewYaw)
{
	Guard->TeleportTo(Location, FRotator(0.f, BodyYaw, 0.f), false, true);
	if (AController* Controller = Guard->GetController())
	{
		FRotator View = Controller->GetControlRotation();
		View.Yaw = ViewYaw;
		Controller->SetControlRotation(View);
	}
}

void ALostPlace::Enter(AGuardCharacter* Guard, const FTransform& FromPanel, int32 Random)
{
	if (!Guard || Visitor || !ExitDoor || ExitSpots.Num() == 0 || !ReturnPoint)
	{
		UE_LOG(LogThirdShift, Warning, TEXT("%s is not ready: it needs an exit door, exit spots and a return point."), *GetName());
		return;
	}

	const AActor* Spot = ExitSpots[FMath::Abs(Random) % ExitSpots.Num()];
	ExitDoor->SetActorLocationAndRotation(Spot->GetActorLocation(), Spot->GetActorRotation());
	ExitDoor->Place = this;

	// Same distance, same side, same direction, but seen from our panel.
	const float Turn = GetActorRotation().Yaw - FromPanel.Rotator().Yaw;
	const FVector Location = GetActorTransform().TransformPositionNoScale(FromPanel.InverseTransformPositionNoScale(Guard->GetActorLocation()));
	Visitor = Guard;
	Put(Guard, Location, Guard->GetActorRotation().Yaw + Turn, Guard->GetControlRotation().Yaw + Turn);
	for (AEnemySpawner* Spawner : Spawners)
	{
		if (Spawner)
		{
			Spawner->SpawnEnemies(Spawner->MaxAlive);
		}
	}
	UE_LOG(LogThirdShift, Display, TEXT("Lost in %s"), *GetName());
}

void ALostPlace::Leave()
{
	AGuardCharacter* Guard = Visitor;
	Visitor = nullptr;
	if (!Guard || !ReturnPoint)
	{
		return;
	}

	const float Yaw = ReturnPoint->GetActorRotation().Yaw;
	Put(Guard, ReturnPoint->GetActorLocation(), Yaw, Yaw);
	if (const APlayerController* Controller = Guard->GetController<APlayerController>(); Controller && Controller->PlayerCameraManager)
	{
		Controller->PlayerCameraManager->StartCameraFade(1.f, 0.f, 0.8f, FLinearColor::Black); // Out of the dark.
	}
	UGameplayStatics::PlaySound2D(this, LeaveSound);
	for (AEnemySpawner* Spawner : Spawners)
	{
		if (Spawner)
		{
			Spawner->RemoveEnemies();
		}
	}
}
