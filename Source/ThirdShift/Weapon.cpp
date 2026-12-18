// Third Shift

#include "Weapon.h"
#include "Components/StaticMeshComponent.h"
#include "Components/DecalComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/Character.h"
#include "Kismet/GameplayStatics.h"
#include "NiagaraFunctionLibrary.h"
#include "Perception/AISense_Hearing.h"
#include "ThirdShift.h"
#include "TimerManager.h"

static const FName MuzzleSocket(TEXT("Muzzle"));
static const FName HeadBone(TEXT("head"));

AWeapon::AWeapon()
{
	PrimaryActorTick.bCanEverTick = false;

	Mesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Mesh"));
	SetRootComponent(Mesh);
	// The gun is only for show. With collision on, it would push its own guard around.
	Mesh->SetCollisionProfileName(TEXT("NoCollision"));

	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Mesh);
	Body->SetCollisionProfileName(TEXT("NoCollision"));

	Flash = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Flash"));
	Flash->SetupAttachment(Mesh, MuzzleSocket);
	Flash->SetCollisionProfileName(TEXT("NoCollision"));
	Flash->SetCastShadow(false);
	Flash->SetVisibility(false);
	FlashLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("FlashLight"));
	FlashLight->SetupAttachment(Mesh, MuzzleSocket);
	FlashLight->SetLightColor(FLinearColor(1.f, 0.62f, 0.25f));
	FlashLight->SetIntensity(9000.f);
	FlashLight->SetAttenuationRadius(900.f);
	FlashLight->SetVisibility(false);
}

void AWeapon::BeginPlay()
{
	Super::BeginPlay();
	if (GetModel() == Body)
	{
		// The flame comes out of the plain model's barrel.
		Flash->AttachToComponent(Body, FAttachmentTransformRules::SnapToTargetNotIncludingScale, MuzzleSocket);
		FlashLight->AttachToComponent(Body, FAttachmentTransformRules::SnapToTargetNotIncludingScale, MuzzleSocket);
	}
	AmmoInMagazine = Data.MagazineSize;
	ReserveAmmo = FMath::Min(Data.StartReserve, Data.MaxReserve);
}

bool AWeapon::IsReloading() const
{
	return GetWorldTimerManager().IsTimerActive(ReloadTimer);
}

bool AWeapon::CanFire() const
{
	return AmmoInMagazine > 0 && !IsReloading() && GetWorld()->GetTimeSeconds() >= NextShotTime;
}

bool AWeapon::CanReload() const
{
	return !IsReloading() && ReserveAmmo > 0 && AmmoInMagazine < Data.MagazineSize;
}

bool AWeapon::Fire(const FVector& Start, const FVector& Direction)
{
	if (!CanFire())
	{
		return false;
	}

	--AmmoInMagazine;
	NextShotTime = GetWorld()->GetTimeSeconds() + Data.FireDelay;

	const float HalfAngle = FMath::DegreesToRadians(Data.SpreadDegrees);
	for (int32 i = 0; i < Data.PelletCount; ++i)
	{
		// VRandCone picks a random direction inside a cone, like pellets leaving a shotgun.
		FirePellet(Start, HalfAngle > 0.f ? FMath::VRandCone(Direction, HalfAngle) : Direction.GetSafeNormal());
	}

	const FVector Muzzle = GetModel()->GetSocketLocation(MuzzleSocket); // Without the socket this is the gun's origin.
	if (Data.FireSound)
	{
		UGameplayStatics::PlaySoundAtLocation(this, Data.FireSound, Muzzle);
	}
	if (Data.MuzzleFlash)
	{
		UNiagaraFunctionLibrary::SpawnSystemAttached(Data.MuzzleFlash, GetModel(), MuzzleSocket, FVector::ZeroVector, FRotator::ZeroRotator, EAttachLocation::SnapToTarget, true);
	}
	ShowFlash(Direction);
	if (Data.GunFireAnimation)
	{
		Mesh->PlayAnimation(Data.GunFireAnimation, false);
	}
	PlayOnOwner(Data.FireMontage);
	EjectShell();

	// The Supervisor will have to ignore the "Gunfire" tag. Every other enemy walks toward it.
	UAISense_Hearing::ReportNoiseEvent(GetWorld(), GetActorLocation(), 1.f, GetOwner(), Data.NoiseRange, TEXT("Gunfire"));

	OnAmmoChanged.Broadcast(AmmoInMagazine, ReserveAmmo);
	return true;
}

void AWeapon::FirePellet(const FVector& Start, const FVector& Direction)
{
	FCollisionQueryParams Params(SCENE_QUERY_STAT(WeaponFire), false, this);
	Params.AddIgnoredActor(GetOwner());

	FHitResult Hit;
	const FVector End = Start + Direction * Data.Range;
	if (!GetWorld()->SweepSingleByChannel(Hit, Start, End, FQuat::Identity, TraceChannel_Weapon, FCollisionShape::MakeSphere(Data.BulletRadius), Params))
	{
		return;
	}

	// A near miss of the head counts as a headshot. Measure from the head to the path of the bullet.
	const USkeletalMeshComponent* Victim = Hit.GetActor() ? Hit.GetActor()->FindComponentByClass<USkeletalMeshComponent>() : nullptr;
	if (Body && Body->DoesSocketExist(HeadBone) && FMath::PointDistToSegment(Body->GetSocketLocation(HeadBone), Start, End) <= Data.HeadshotRadius)
	{
		Hit.BoneName = HeadBone;
	}

	// "Point damage" carries the hit along, including the bone. That is how the enemy knows it was a headshot.
	AController* Shooter = GetInstigatorController();
	UGameplayStatics::ApplyPointDamage(Hit.GetActor(), Data.DamagePerPellet, Direction, Hit, Shooter, this, nullptr);

	if (Data.ImpactEffect)
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, Data.ImpactEffect, Hit.ImpactPoint, Hit.ImpactNormal.Rotation());
	}
	LeaveHole(Hit);
}

void AWeapon::LeaveHole(const FHitResult& Hit) const
{
	// No holes in people or monsters, and none in things that are already gone.
	UPrimitiveComponent* Surface = Hit.GetComponent();
	if (Data.HoleDecals.IsEmpty() || !Surface || Cast<APawn>(Hit.GetActor()) || !Surface->bReceivesDecals || !IsValid(Hit.GetActor()) || Hit.GetActor()->IsHidden())
	{
		return;
	}
	UMaterialInterface* Hole = Data.HoleDecals[FMath::RandRange(0, Data.HoleDecals.Num() - 1)];
	// A decal is a box that paints on whatever is inside it, along its X axis. So: X into the wall, turned at random.
	FRotator Facing = (-Hit.ImpactNormal).Rotation();
	Facing.Roll = FMath::FRandRange(0.f, 360.f);
	const float Size = Data.HoleSize * FMath::FRandRange(0.85f, 1.15f);
	// Attached, so a hole in a door goes up with the door. It fades out after a while, so there are never too many.
	if (UDecalComponent* Decal = UGameplayStatics::SpawnDecalAttached(Hole, FVector(4.f, Size / 2.f, Size / 2.f), Surface, NAME_None, Hit.ImpactPoint, Facing, EAttachLocation::KeepWorldPosition, HoleLifeSpan))
	{
		Decal->SetFadeScreenSize(0.0015f);
		Decal->SetFadeOut(HoleLifeSpan - 5.f, 5.f, false);
	}
}

void AWeapon::ShowFlash(const FVector& Direction)
{
	if (Data.FlashMeshes.Num() == 0)
	{
		return;
	}
	FRotator Turn = Direction.Rotation();
	Turn.Roll = FMath::FRandRange(0.f, 360.f); // So the same flame never looks the same twice.
	Flash->SetStaticMesh(Data.FlashMeshes[FMath::RandRange(0, Data.FlashMeshes.Num() - 1)]);
	Flash->SetWorldRotation(Turn);
	Flash->SetWorldScale3D(FVector(Data.FlashSize * FMath::FRandRange(0.8f, 1.2f)));
	Flash->SetVisibility(true);
	FlashLight->SetVisibility(true);
	GetWorldTimerManager().SetTimer(FlashTimer, this, &AWeapon::HideFlash, 0.05f, false);
}

void AWeapon::HideFlash()
{
	Flash->SetVisibility(false);
	FlashLight->SetVisibility(false);
}

void AWeapon::EjectShell() const
{
	static const FName EjectSocket(TEXT("ShellEject"));
	if (!Data.ShellClass || !GetOwner())
	{
		return;
	}
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	const FTransform Socket = GetModel()->GetSocketTransform(EjectSocket);
	const AActor* Shell = GetWorld()->SpawnActor<AActor>(Data.ShellClass, FTransform(Socket.GetRotation(), Socket.GetLocation()), Params);
	if (UStaticMeshComponent* Case = Shell ? Shell->FindComponentByClass<UStaticMeshComponent>() : nullptr)
	{
		const FVector Speed = GetOwner()->GetActorRightVector() * Data.ShellSpeed.X + GetOwner()->GetActorUpVector() * Data.ShellSpeed.Y;
		Case->AddImpulse(Speed, NAME_None, true); // true = a speed, no matter how heavy it is.
	}
}

void AWeapon::AttachTo(USkeletalMeshComponent* Guard, bool bInHand)
{
	AttachToComponent(Guard, FAttachmentTransformRules::SnapToTargetNotIncludingScale, bInHand ? Data.HandSocket : Data.HolsterSocket);
	if (!bInHand)
	{
		AddActorLocalTransform(Data.HolsterOffset);
	}
	SetActorHiddenInGame(!bInHand && Data.bHiddenWhenHolstered);
}

USceneComponent* AWeapon::GetModel() const
{
	return Body && Body->GetStaticMesh() ? static_cast<USceneComponent*>(Body) : static_cast<USceneComponent*>(Mesh);
}

void AWeapon::StartReload()
{
	if (!CanReload())
	{
		return;
	}
	PlayOnOwner(Data.ReloadMontage);
	GetWorldTimerManager().SetTimer(ReloadTimer, this, &AWeapon::FinishReloadStep, Data.ReloadTime, false);
}

void AWeapon::FinishReloadStep()
{
	const int32 Missing = Data.MagazineSize - AmmoInMagazine;
	const int32 Loaded = FMath::Min3(Missing, ReserveAmmo, Data.bLoadsOneAtATime ? 1 : Missing);
	AmmoInMagazine += Loaded;
	ReserveAmmo -= Loaded;

	GetWorldTimerManager().ClearTimer(ReloadTimer);
	OnAmmoChanged.Broadcast(AmmoInMagazine, ReserveAmmo);

	if (Data.bLoadsOneAtATime)
	{
		StartReload(); // Load the next shell. Does nothing when full or out of shells.
	}
}

void AWeapon::CancelReload()
{
	GetWorldTimerManager().ClearTimer(ReloadTimer);
}

int32 AWeapon::AddReserveAmmo(int32 Amount)
{
	const int32 Added = FMath::Clamp(Amount, 0, Data.MaxReserve - ReserveAmmo);
	ReserveAmmo += Added;
	OnAmmoChanged.Broadcast(AmmoInMagazine, ReserveAmmo);
	return Added;
}

void AWeapon::PlayOnOwner(UAnimMontage* Montage) const
{
	if (ACharacter* Character = Cast<ACharacter>(GetOwner()); Character && Montage)
	{
		Character->PlayAnimMontage(Montage);
	}
}
