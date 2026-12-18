// Third Shift

#include "WeaponWall.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GuardCharacter.h"
#include "Kismet/GameplayStatics.h"
#include "Weapon.h"

const FString AWeaponWall::SlotName = TEXT("Armory");

AWeaponWall::AWeaponWall()
{
	PrimaryActorTick.bCanEverTick = false;
	Rack = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Rack"));
	SetRootComponent(Rack);
	Rack->SetCollisionProfileName(TEXT("BlockAll"));
}

void AWeaponWall::BeginPlay()
{
	Super::BeginPlay();
	if (const UArmorySave* Saved = Cast<UArmorySave>(UGameplayStatics::LoadGameFromSlot(SlotName, 0)))
	{
		for (const FSoftClassPath& Path : Saved->Weapons)
		{
			if (UClass* Class = Path.TryLoadClass<AWeapon>(); Class && Stored.Num() < Hooks.Num())
			{
				Stored.Add(Class);
			}
		}
	}
	ShowGuns();
}

void AWeaponWall::ClearSaved()
{
	UGameplayStatics::DeleteGameInSlot(SlotName, 0);
}

void AWeaponWall::Save() const
{
	UArmorySave* Saved = Cast<UArmorySave>(UGameplayStatics::CreateSaveGameObject(UArmorySave::StaticClass()));
	for (const TSubclassOf<AWeapon>& Class : Stored)
	{
		Saved->Weapons.Add(FSoftClassPath(Class.Get()));
	}
	UGameplayStatics::SaveGameToSlot(Saved, SlotName, 0);
}

int32 AWeaponWall::FindTakeable(const AGuardCharacter* Guard) const
{
	if (!Guard->HasFreeSlot())
	{
		return INDEX_NONE;
	}
	return Stored.IndexOfByPredicate([Guard](const TSubclassOf<AWeapon>& Class) { return !Guard->HasWeapon(Class); });
}

bool AWeaponWall::CanHang(const AGuardCharacter* Guard) const
{
	const AWeapon* Weapon = Guard->GetEquippedWeapon();
	return Weapon && Stored.Num() < Hooks.Num() && Guard->CountWeapons() > 1 && !Weapon->IsReloading();
}

bool AWeaponWall::CanInteract_Implementation(const AActor* Interactor) const
{
	const AGuardCharacter* Guard = Cast<AGuardCharacter>(Interactor);
	return Guard && GetDistanceTo(Guard) <= UseDistance && (FindTakeable(Guard) != INDEX_NONE || CanHang(Guard));
}

void AWeaponWall::Interact_Implementation(AActor* Interactor)
{
	AGuardCharacter* Guard = Cast<AGuardCharacter>(Interactor);
	if (!Guard || !CanInteract_Implementation(Guard))
	{
		return;
	}
	if (const int32 Take = FindTakeable(Guard); Take != INDEX_NONE)
	{
		const TSubclassOf<AWeapon> Class = Stored[Take];
		if (Guard->GiveWeapon(Class))
		{
			Stored.RemoveAt(Take);
			Guard->ShowMessage(FText::Format(NSLOCTEXT("WeaponWall", "Took", "TOOK THE {0}"), GetDefault<AWeapon>(Class)->Data.WeaponName), 2.f);
		}
	}
	else if (const TSubclassOf<AWeapon> Hung = Guard->TakeEquippedWeapon())
	{
		Stored.Add(Hung);
		Guard->ShowMessage(FText::Format(NSLOCTEXT("WeaponWall", "Hung", "{0} STAYS ON THE WALL FOR NEXT NIGHT"), GetDefault<AWeapon>(Hung)->Data.WeaponName), 3.f);
	}
	UGameplayStatics::PlaySoundAtLocation(this, HangSound, GetActorLocation());
	Save();
	ShowGuns();
}

void AWeaponWall::ShowGuns()
{
	for (USceneComponent* Old : Shown)
	{
		if (Old)
		{
			Old->DestroyComponent();
		}
	}
	Shown.Reset();
	// A copy of each gun's model hangs on its hook: the plain model if it has one, else the model with bones.
	for (int32 i = 0; i < Stored.Num() && i < Hooks.Num(); ++i)
	{
		const AWeapon* Gun = GetDefault<AWeapon>(Stored[i]);
		USceneComponent* Copy = nullptr;
		if (Gun->Body && Gun->Body->GetStaticMesh())
		{
			UStaticMeshComponent* Plain = NewObject<UStaticMeshComponent>(this);
			Plain->SetStaticMesh(Gun->Body->GetStaticMesh());
			Copy = Plain;
		}
		else if (Gun->Mesh && Gun->Mesh->GetSkeletalMeshAsset())
		{
			USkeletalMeshComponent* Boned = NewObject<USkeletalMeshComponent>(this);
			Boned->SetSkeletalMeshAsset(Gun->Mesh->GetSkeletalMeshAsset());
			Copy = Boned;
		}
		if (Copy)
		{
			Cast<UPrimitiveComponent>(Copy)->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Copy->SetupAttachment(Rack);
			Copy->SetRelativeTransform(Hooks[i]);
			Copy->RegisterComponent();
			Shown.Add(Copy);
		}
	}
}

// --- Pickup ---

AWeaponPickup::AWeaponPickup()
{
	PrimaryActorTick.bCanEverTick = false;
	Model = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Model"));
	SetRootComponent(Model);
	Model->SetCollisionProfileName(TEXT("BlockAll"));
}

bool AWeaponPickup::CanInteract_Implementation(const AActor* Interactor) const
{
	const AGuardCharacter* Guard = Cast<AGuardCharacter>(Interactor);
	return Guard && WeaponClass && GetDistanceTo(Guard) <= UseDistance && (Guard->HasFreeSlot() || Guard->HasWeapon(WeaponClass));
}

void AWeaponPickup::Interact_Implementation(AActor* Interactor)
{
	AGuardCharacter* Guard = Cast<AGuardCharacter>(Interactor);
	if (Guard && CanInteract_Implementation(Guard) && Guard->GiveWeapon(WeaponClass))
	{
		Guard->ShowMessage(FText::Format(NSLOCTEXT("WeaponPickup", "Got", "{0} PICKED UP. HANG IT ON THE WEAPON WALL TO KEEP IT"), GetDefault<AWeapon>(WeaponClass)->Data.WeaponName), 4.f);
		UGameplayStatics::PlaySoundAtLocation(this, PickupSound, GetActorLocation());
		Destroy();
	}
}
