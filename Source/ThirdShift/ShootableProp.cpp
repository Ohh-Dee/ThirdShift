// Third Shift

#include "ShootableProp.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/StaticMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Perception/AISense_Hearing.h"
#include "SurfaceGlow.h"
#include "ThirdShift.h"
#include "TimerManager.h"

AShootableProp::AShootableProp()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false; // Only ticks while it sparks.

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	SetRootComponent(Mesh);
	Mesh->SetCollisionProfileName(TEXT("BlockAll"));

	Spark = CreateDefaultSubobject<UPointLightComponent>(TEXT("Spark"));
	Spark->SetupAttachment(Mesh);
	Spark->SetVisibility(false);
	Spark->SetIntensityUnits(ELightUnits::Candelas);
	Spark->SetIntensity(60.f);
	Spark->SetLightColor(FLinearColor(0.55f, 0.75f, 1.f));
	Spark->SetAttenuationRadius(300.f);
	Spark->SetCastShadows(false);
}

float AShootableProp::TakeDamage(float DamageAmount, const FDamageEvent& DamageEvent, AController* EventInstigator, AActor* DamageCauser)
{
	const float Taken = Super::TakeDamage(DamageAmount, DamageEvent, EventInstigator, DamageCauser);
	if (bBroken || DamageAmount <= 0.f)
	{
		return Taken;
	}
	Health -= DamageAmount;
	if (Health <= 0.f)
	{
		FVector Direction = FVector::ZeroVector;
		if (DamageEvent.IsOfType(FPointDamageEvent::ClassID))
		{
			Direction = static_cast<const FPointDamageEvent&>(DamageEvent).ShotDirection;
		}
		Break(Direction);
	}
	return DamageAmount;
}

void AShootableProp::Break(FVector Direction)
{
	if (bBroken)
	{
		return;
	}
	bBroken = true;
	UGameplayStatics::PlaySoundAtLocation(this, BreakSound, GetActorLocation());
	// Breaking glass is loud: monsters nearby come to look.
	UAISense_Hearing::ReportNoiseEvent(GetWorld(), GetActorLocation(), 1.f, nullptr, NoiseRange, TEXT("Break"));

	Shatter(Direction.IsNearlyZero() ? -GetActorForwardVector() : Direction.GetSafeNormal());
	if (BrokenMesh)
	{
		Mesh->SetStaticMesh(BrokenMesh);
		SurfaceGlow::SwitchOff(this); // A smashed screen shows nothing.
	}
	else
	{
		Mesh->SetVisibility(false);
	}
	if (bStillBlocksPawns)
	{
		// Bullets and eyes go through now. Bodies do not: nobody climbs through the window.
		Mesh->SetCollisionResponseToAllChannels(ECR_Ignore);
		Mesh->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	}
	else if (!BrokenMesh)
	{
		Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
	if (SparkTime > 0.f)
	{
		SparkLeft = SparkTime;
		Spark->SetVisibility(true);
		SetActorTickEnabled(true);
	}
	OnBroken.Broadcast();
}

void AShootableProp::Shatter(const FVector& Direction)
{
	if (ShardMeshes.IsEmpty() || ShardCount <= 0)
	{
		return;
	}
	// The pieces start all over the old surface, and fly a little in the direction of the shot.
	const FBox Box = Mesh->CalcBounds(Mesh->GetComponentTransform()).GetBox();
	for (int32 i = 0; i < ShardCount; ++i)
	{
		UStaticMeshComponent* Shard = NewObject<UStaticMeshComponent>(this);
		Shard->SetStaticMesh(ShardMeshes[FMath::RandRange(0, ShardMeshes.Num() - 1)]);
		Shard->SetMaterial(0, Mesh->GetMaterial(0));
		Shard->SetWorldLocationAndRotation(FMath::RandPointInBox(Box), FRotator(FMath::FRandRange(0.f, 360.f), FMath::FRandRange(0.f, 360.f), FMath::FRandRange(0.f, 360.f)));
		Shard->SetWorldScale3D(FVector(FMath::FRandRange(0.6f, 1.3f)));
		// Pieces only bump into the floor and walls, never into people (or they would trip over them) or bullets.
		Shard->SetCollisionObjectType(ECC_PhysicsBody);
		Shard->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		Shard->SetCollisionResponseToAllChannels(ECR_Ignore);
		Shard->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
		Shard->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
		Shard->SetCanEverAffectNavigation(false);
		Shard->SetCastShadow(false);
		Shard->RegisterComponent();
		Shard->SetSimulatePhysics(true);
		Shard->AddImpulse((Direction * FMath::FRandRange(80.f, 220.f) + FMath::VRand() * 60.f) * Shard->GetMass());
		Shards.Add(Shard);
	}
	GetWorldTimerManager().SetTimer(ShardTimer, this, &AShootableProp::ClearShards, ShardLife);
}

void AShootableProp::ClearShards()
{
	for (UStaticMeshComponent* Shard : Shards)
	{
		if (Shard)
		{
			Shard->DestroyComponent();
		}
	}
	Shards.Reset();
}

void AShootableProp::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	// Sparks: the light flickers, brighter at the start.
	SparkLeft -= DeltaTime;
	Spark->SetIntensity(FMath::FRand() < 0.5f ? 0.f : 80.f * FMath::Clamp(SparkLeft / SparkTime, 0.f, 1.f) + 10.f);
	if (SparkLeft <= 0.f)
	{
		Spark->SetVisibility(false);
		SetActorTickEnabled(false);
	}
}
