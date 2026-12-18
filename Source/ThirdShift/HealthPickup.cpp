// Third Shift

#include "HealthPickup.h"
#include "Components/StaticMeshComponent.h"
#include "GuardCharacter.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"

AHealthPickup::AHealthPickup()
{
	PrimaryActorTick.bCanEverTick = false;
	Model = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Model"));
	SetRootComponent(Model);
	// Small things on shelves and floors: the interact trace must hit them, but nobody should trip over them.
	Model->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Model->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	Model->SetCanEverAffectNavigation(false);
}

void AHealthPickup::BeginPlay()
{
	Super::BeginPlay();
	SetAvailable(FMath::FRand() < SpawnChance);
}

void AHealthPickup::SetAvailable(bool bNewAvailable)
{
	bAvailable = bNewAvailable;
	SetActorHiddenInGame(!bAvailable);
	SetActorEnableCollision(bAvailable);
}

bool AHealthPickup::CanInteract_Implementation(const AActor* Interactor) const
{
	const AGuardCharacter* Guard = Cast<AGuardCharacter>(Interactor);
	return bAvailable && Guard && !Guard->IsDead() && Guard->Health < Guard->MaxHealth && GetDistanceTo(Guard) <= UseDistance;
}

void AHealthPickup::Interact_Implementation(AActor* Interactor)
{
	AGuardCharacter* Guard = Cast<AGuardCharacter>(Interactor);
	if (!Guard || !CanInteract_Implementation(Guard) || Guard->Heal(HealAmount) <= 0.f)
	{
		return;
	}
	Guard->ShowMessage(FText::Format(NSLOCTEXT("HealthPickup", "Used", "{0}: +{1} HEALTH"), ItemName, FText::AsNumber(FMath::RoundToInt(HealAmount))), 2.f);
	UGameplayStatics::PlaySoundAtLocation(this, UseSound, GetActorLocation());
	SetAvailable(false);
	if (RespawnTime > 0.f)
	{
		GetWorldTimerManager().SetTimer(RespawnTimer, this, &AHealthPickup::Respawn, RespawnTime, false);
	}
}
