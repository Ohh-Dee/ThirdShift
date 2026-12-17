// Third Shift

#include "Mannequin.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "GameFramework/Controller.h"
#include "Kismet/GameplayStatics.h"

AMannequin::AMannequin()
{
	PrimaryActorTick.bCanEverTick = true;
	WalkSpeed = 90.f;
	ChaseSpeed = 340.f; // A little slower than the guard walks.
	MaxHealth = 8.f;
	AttackDamage = 30.f;
	AttackWindup = 0.35f;
}

bool AMannequin::IsWatched() const
{
	const APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Camera || !Player)
	{
		return false;
	}

	// Check the head and the middle, so a table in between does not hide it.
	const FVector Eye = Camera->GetCameraLocation();
	for (const float Height : { 70.f, 0.f })
	{
		const FVector Spot = GetActorLocation() + FVector(0.f, 0.f, Height);
		const FVector Way = (Spot - Eye).GetSafeNormal();
		if (FVector::DotProduct(Way, Camera->GetCameraRotation().Vector()) < FMath::Cos(FMath::DegreesToRadians(WatchAngle)))
		{
			continue;
		}
		FCollisionQueryParams Params(SCENE_QUERY_STAT(MannequinWatched), false, this);
		Params.AddIgnoredActor(Player);
		if (!GetWorld()->LineTraceTestByChannel(Eye, Spot, ECC_Visibility, Params))
		{
			return true;
		}
	}
	return false;
}

void AMannequin::SetWatched(bool bNewWatched)
{
	if (bWatched == bNewWatched)
	{
		return;
	}
	bWatched = bNewWatched;
	// This slows down only this character: its walking and its animation. Zero is not allowed, so take almost zero.
	CustomTimeDilation = bWatched ? 0.0001f : 1.f;
	// The brain is another actor with its own time. Left on, it would turn the body and attack while you look.
	if (AController* Brain = GetController())
	{
		Brain->SetActorTickEnabled(!bWatched);
	}
	if (bWatched)
	{
		CancelAttack(); // Turning around in time saves the player.
	}
}

void AMannequin::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	SetWatched(bFreezesWhenWatched && !IsDead() && IsWatched());
}

void AMannequin::Die()
{
	SetWatched(false); // Or it would never fall down.
	SetActorTickEnabled(false);
	Super::Die();
}
