// Third Shift

#include "LostPlace.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/LightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Light.h"
#include "EnemySpawner.h"
#include "ExitDoor.h"
#include "GuardCharacter.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "RoomVariant.h"
#include "ShiftEnemy.h"
#include "ShiftEnemyController.h"
#include "ShiftLight.h"
#include "ShiftManager.h"
#include "Supervisor.h"
#include "ThirdShift.h"
#include "TimerManager.h"

ALostPlace::ALostPlace()
{
	PrimaryActorTick.bCanEverTick = true; // Only during a visit, to move the weather along.
	PrimaryActorTick.bStartWithTickEnabled = false;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));

	Weather = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Weather"));
	Weather->SetupAttachment(RootComponent);
	Weather->SetUsingAbsoluteLocation(true);
	Weather->SetUsingAbsoluteRotation(true);
	Weather->SetCollisionProfileName(TEXT("NoCollision"));
	Weather->SetCanEverAffectNavigation(false);
	Weather->SetCastShadow(false);
	Weather->SetVisibility(false);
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

void ALostPlace::Enter(AGuardCharacter* Guard, const FTransform& FromPanel, int32 Random, const ARoomVariant* Room)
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
	CopyRoom(Room, FromPanel); // Before the guard arrives, or they would fall.
	Put(Guard, Location, Guard->GetActorRotation().Yaw + Turn, Guard->GetControlRotation().Yaw + Turn);
	for (AEnemySpawner* Spawner : Spawners)
	{
		if (Spawner)
		{
			Wake(Spawner, Spawner->MaxAlive);
		}
	}
	GetWorldTimerManager().SetTimer(HuntTimer, this, &ALostPlace::Hunt, HuntInterval, true);
	GetWorldTimerManager().SetTimer(ReinforceTimer, this, &ALostPlace::Reinforce, ReinforceInterval, true);
	GetWorldTimerManager().SetTimer(BossTimer, this, &ALostPlace::BringBoss, BossDelay, false);
	if (Weather->GetStaticMesh())
	{
		Weather->SetVisibility(true);
		SetActorTickEnabled(true);
	}
	if (LightningLight)
	{
		MoonBrightness = LightningLight->GetLightComponent()->Intensity;
		FlashesLeft = 0;
		GetWorldTimerManager().SetTimer(FlashTimer, this, &ALostPlace::Flash, 5.f, false);
	}
	UE_LOG(LogThirdShift, Display, TEXT("Lost in %s"), *GetName());
}

void ALostPlace::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const APlayerController* Controller = Visitor ? Visitor->GetController<APlayerController>() : nullptr;
	if (!Controller || !Controller->PlayerCameraManager)
	{
		return;
	}
	// The snow falls on round walls around the camera. Inside the room it must not snow, so there the walls stand around the whole room.
	FVector Where = Controller->PlayerCameraManager->GetCameraLocation();
	float Size = 1.f;
	if (RoomCopy)
	{
		const FVector Away = RoomCopy->GetActorTransform().InverseTransformPosition(Where);
		if (FMath::Max(FMath::Abs(Away.X), FMath::Abs(Away.Y)) < 420.f)
		{
			Where = RoomCopy->GetActorLocation();
			Size = 4.2f;
		}
	}
	Weather->SetWorldLocation(Where);
	Weather->SetWorldScale3D(FVector(Size));
}

void ALostPlace::Flash()
{
	ULightComponent* Moon = LightningLight->GetLightComponent();
	if (FlashesLeft <= 0)
	{
		// A new strike: two or three flashes, each one on and off. The thunder needs time to get here.
		FlashesLeft = 2 * FMath::RandRange(2, 3);
		GetWorldTimerManager().SetTimer(ThunderTimer, this, &ALostPlace::Thunder, FMath::FRandRange(0.6f, 2.2f), false);
	}
	--FlashesLeft;
	Moon->SetIntensity(FlashesLeft % 2 ? MoonBrightness * FMath::FRandRange(8.f, 16.f) : MoonBrightness);
	const float Wait = FlashesLeft > 0 ? FMath::FRandRange(0.04f, 0.14f) : FMath::FRandRange(7.f, 18.f);
	GetWorldTimerManager().SetTimer(FlashTimer, this, &ALostPlace::Flash, Wait, false);
}

void ALostPlace::Thunder()
{
	UGameplayStatics::PlaySound2D(this, ThunderSound, FMath::FRandRange(0.6f, 1.f), FMath::FRandRange(0.85f, 1.1f));
}

void ALostPlace::Wake(AEnemySpawner* Spawner, int32 Count)
{
	const TArray<AShiftEnemy*> Before = Spawner->GetAliveEnemies(); // Those are angry already. Twice would be far too fast.
	Spawner->SpawnEnemies(FMath::Min(Count, MaxEnemies - CountEnemies()));
	for (AShiftEnemy* Enemy : Spawner->GetAliveEnemies())
	{
		if (!Before.Contains(Enemy))
		{
			Enemy->AttackInterval *= AttackPause;
			if (Enemy->ChaseSpeed < 100.f)
			{
				Enemy->Hurry(HurryFactor);
			}
		}
	}
}

int32 ALostPlace::CountEnemies() const
{
	int32 Count = 0;
	for (const AEnemySpawner* Spawner : Spawners)
	{
		Count += Spawner ? Spawner->GetAliveCount() : 0;
	}
	return Count;
}

void ALostPlace::Reinforce()
{
	if (!Visitor || Visitor->IsDead())
	{
		return;
	}
	// One more everywhere, up to what each spawner allows. A spawner right next to the player does nothing.
	for (AEnemySpawner* Spawner : Spawners)
	{
		if (Spawner)
		{
			Wake(Spawner, 1);
		}
	}
}

void ALostPlace::CopyRoom(const ARoomVariant* Room, const FTransform& FromPanel)
{
	if (!Room)
	{
		return;
	}
	const FTransform There = Room->GetActorTransform().GetRelativeTransform(FromPanel) * GetActorTransform();
	RoomCopy = GetWorld()->SpawnActor<ARoomVariant>(Room->GetClass(), There);
	const AShiftManager* Manager = AShiftManager::GetShiftManager(this);
	if (RoomCopy && Manager && Manager->bPowerOut)
	{
		// New lamps are lit. In a blackout the real ones are not.
		TArray<AActor*> Lamps;
		RoomCopy->GetAttachedActors(Lamps);
		for (AActor* Lamp : Lamps)
		{
			if (AShiftLight* Light = Cast<AShiftLight>(Lamp))
			{
				Light->SetPowered(Light->bEmergency);
			}
		}
	}
}

void ALostPlace::Hunt()
{
	if (!Visitor || Visitor->IsDead())
	{
		return;
	}
	for (const AEnemySpawner* Spawner : Spawners)
	{
		for (const AShiftEnemy* Enemy : Spawner ? Spawner->GetAliveEnemies() : TArray<AShiftEnemy*>())
		{
			if (AShiftEnemyController* Brain = Enemy->GetController<AShiftEnemyController>())
			{
				Brain->Investigate(Visitor->GetActorLocation());
			}
		}
	}
}

void ALostPlace::BringBoss()
{
	if (!Visitor || Visitor->IsDead() || !BossClass)
	{
		return;
	}
	const AEnemySpawner* Farthest = nullptr;
	for (const AEnemySpawner* Spawner : Spawners)
	{
		if (Spawner && (!Farthest || Spawner->GetDistanceTo(Visitor) > Farthest->GetDistanceTo(Visitor)))
		{
			Farthest = Spawner;
		}
	}
	if (Farthest)
	{
		Boss = AShiftManager::SpawnBossAt(Farthest, BossClass);
		UGameplayStatics::PlaySound2D(this, BossSound);
	}
}

void ALostPlace::Leave()
{
	GetWorldTimerManager().ClearTimer(HuntTimer);
	GetWorldTimerManager().ClearTimer(BossTimer);
	GetWorldTimerManager().ClearTimer(ReinforceTimer);
	GetWorldTimerManager().ClearTimer(FlashTimer);
	GetWorldTimerManager().ClearTimer(ThunderTimer);
	Weather->SetVisibility(false);
	SetActorTickEnabled(false);
	if (Visitor && LightningLight)
	{
		LightningLight->GetLightComponent()->SetIntensity(MoonBrightness);
	}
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
	if (Boss)
	{
		Boss->Destroy();
		Boss = nullptr;
	}
	if (RoomCopy)
	{
		RoomCopy->Destroy(); // Its lamps are child actors and go with it.
		RoomCopy = nullptr;
	}
}
