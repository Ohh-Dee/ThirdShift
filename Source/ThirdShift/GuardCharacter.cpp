// Third Shift

#include "GuardCharacter.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "GuardHUDWidget.h"
#include "InputActionValue.h"
#include "InputMappingContext.h"
#include "Perception/AISense_Hearing.h"
#include "SecurityDesk.h"
#include "SecurityInteractable.h"
#include "Weapon.h"

AGuardCharacter::AGuardCharacter()
{
	PrimaryActorTick.bCanEverTick = true;

	GetCapsuleComponent()->InitCapsuleSize(35.f, 90.f);

	// The mouse turns the camera. The body turns toward where it walks, until aiming starts.
	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;
	GetCharacterMovement()->bOrientRotationToMovement = true;
	GetCharacterMovement()->RotationRate = FRotator(0.f, 540.f, 0.f);
	GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;

	CameraArm = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraArm"));
	CameraArm->SetupAttachment(RootComponent);
	CameraArm->TargetArmLength = DefaultArmLength;
	CameraArm->SocketOffset = FVector(0.f, 55.f, 65.f); // Over the right shoulder.
	CameraArm->bUsePawnControlRotation = true;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(CameraArm, USpringArmComponent::SocketName);
	Camera->bUsePawnControlRotation = false;

	HUDClass = UGuardHUDWidget::StaticClass();
}

void AGuardCharacter::BeginPlay()
{
	Super::BeginPlay();
	Health = MaxHealth;
	UpdateMoveSpeed();
	SpawnWeapons();
}

// --- Input ---

void AGuardCharacter::PawnClientRestart()
{
	Super::PawnClientRestart();

	// Runs when a player takes control of this guard. Switch on their keys.
	const APlayerController* PlayerController = GetController<APlayerController>();
	const ULocalPlayer* LocalPlayer = PlayerController ? PlayerController->GetLocalPlayer() : nullptr;
	UEnhancedInputLocalPlayerSubsystem* Input = LocalPlayer ? LocalPlayer->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>() : nullptr;
	if (Input)
	{
		for (const UInputMappingContext* Context : MappingContexts)
		{
			if (Context)
			{
				Input->AddMappingContext(Context, 0);
			}
		}
	}

	if (LocalPlayer && HUDClass && !GuardHUD)
	{
		GuardHUD = CreateWidget<UGuardHUDWidget>(GetController<APlayerController>(), HUDClass);
		GuardHUD->AddToViewport();
	}
}

void AGuardCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	if (!Input)
	{
		return;
	}

	// Started = the key goes down. Triggered = every frame while it is held. Completed = it comes up.
	if (MoveAction)
	{
		Input->BindAction(MoveAction, ETriggerEvent::Triggered, this, &AGuardCharacter::Move);
	}
	if (LookAction)
	{
		Input->BindAction(LookAction, ETriggerEvent::Triggered, this, &AGuardCharacter::Look);
	}
	if (SprintAction)
	{
		Input->BindAction(SprintAction, ETriggerEvent::Started, this, &AGuardCharacter::StartSprint);
		Input->BindAction(SprintAction, ETriggerEvent::Completed, this, &AGuardCharacter::StopSprint);
	}
	if (AimAction)
	{
		Input->BindAction(AimAction, ETriggerEvent::Started, this, &AGuardCharacter::StartAim);
		Input->BindAction(AimAction, ETriggerEvent::Completed, this, &AGuardCharacter::StopAim);
	}
	if (InteractAction)
	{
		Input->BindAction(InteractAction, ETriggerEvent::Started, this, &AGuardCharacter::StartInteract);
		Input->BindAction(InteractAction, ETriggerEvent::Completed, this, &AGuardCharacter::StopInteract);
	}
	if (FireAction)
	{
		Input->BindAction(FireAction, ETriggerEvent::Started, this, &AGuardCharacter::Fire);
	}
	if (ReloadAction)
	{
		Input->BindAction(ReloadAction, ETriggerEvent::Started, this, &AGuardCharacter::Reload);
	}
	for (int32 i = 0; i < WeaponActions.Num(); ++i)
	{
		if (WeaponActions[i])
		{
			Input->BindAction(WeaponActions[i], ETriggerEvent::Started, this, &AGuardCharacter::EquipWeapon, i);
		}
	}
}

void AGuardCharacter::Move(const FInputActionValue& Value)
{
	const FVector2D Input = Value.Get<FVector2D>(); // X = right, Y = forward

	// "Forward" means where the camera looks, but flat. Otherwise looking down would walk into the floor.
	const FRotator Yaw(0.f, GetControlRotation().Yaw, 0.f);
	AddMovementInput(Yaw.RotateVector(FVector::ForwardVector), Input.Y);
	AddMovementInput(Yaw.RotateVector(FVector::RightVector), Input.X);
}

void AGuardCharacter::Look(const FInputActionValue& Value)
{
	const FVector2D Input = Value.Get<FVector2D>();
	AddControllerYawInput(Input.X);
	AddControllerPitchInput(Input.Y);
}

// --- Walking, sprinting, aiming ---

bool AGuardCharacter::IsSprinting() const
{
	return bWantsToSprint && !bIsAiming && !bIsDead && !IsAtDesk() && GetVelocity().SizeSquared2D() > FMath::Square(50.f);
}

void AGuardCharacter::SetSprinting(bool bNewSprinting)
{
	bWantsToSprint = bNewSprinting;
	UpdateMoveSpeed();
}

void AGuardCharacter::SetAiming(bool bNewAiming)
{
	bIsAiming = bNewAiming && !bIsDead && !IsAtDesk();

	// While aiming, the body faces where the camera looks and walks sideways instead of turning.
	bUseControllerRotationYaw = bIsAiming;
	GetCharacterMovement()->bOrientRotationToMovement = !bIsAiming;
	UpdateMoveSpeed();
	if (bIsAiming)
	{
		SetHolstered(false);
	}
}

void AGuardCharacter::UpdateMoveSpeed()
{
	GetCharacterMovement()->MaxWalkSpeed = bIsAiming ? AimWalkSpeed : (bWantsToSprint ? SprintSpeed : WalkSpeed);
}

void AGuardCharacter::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	// Glide to the new camera position instead of jumping there.
	CameraArm->TargetArmLength = FMath::FInterpTo(CameraArm->TargetArmLength, bIsAiming ? AimArmLength : DefaultArmLength, DeltaTime, AimZoomSpeed);
	Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView, bIsAiming ? AimFOV : DefaultFOV, DeltaTime, AimZoomSpeed));

	UpdateSprintNoise(DeltaTime);

	SecondsSinceAiming = bIsAiming ? 0.f : SecondsSinceAiming + DeltaTime;
	if (!bHolstered && SecondsSinceAiming > HolsterDelay)
	{
		SetHolstered(true);
	}
}

void AGuardCharacter::UpdateSprintNoise(float DeltaTime)
{
	NextNoiseIn -= DeltaTime;
	if (NextNoiseIn <= 0.f && IsSprinting())
	{
		// Enemies with the Hearing sense get this location. The tag tells them what they heard.
		NextNoiseIn = SprintNoiseInterval;
		UAISense_Hearing::ReportNoiseEvent(GetWorld(), GetActorLocation(), 1.f, this, SprintNoiseRange, TEXT("Sprint"));
	}
}

// --- Using things ---

AActor* AGuardCharacter::FindInteractable() const
{
	if (bIsDead)
	{
		return nullptr;
	}

	// Start at the camera, so the player uses exactly what is in the middle of the screen.
	const FVector Start = Camera->GetComponentLocation();
	const FVector Direction = GetControlRotation().Vector();
	const FVector End = Start + Direction * (CameraArm->TargetArmLength + InteractDistance);

	FCollisionQueryParams Params(SCENE_QUERY_STAT(GuardInteract), false, this);
	TArray<AActor*> Attached; // The gun in the guard's hand must not be in the way.
	GetAttachedActors(Attached);
	Params.AddIgnoredActors(Attached);

	FHitResult Hit;
	if (!GetWorld()->SweepSingleByChannel(Hit, Start, End, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(InteractRadius), Params))
	{
		return nullptr;
	}

	AActor* Actor = Hit.GetActor();
	const bool bUsable = Actor && Actor->Implements<USecurityInteractable>() && ISecurityInteractable::Execute_CanInteract(Actor, this);
	return bUsable ? Actor : nullptr;
}

void AGuardCharacter::StartInteract()
{
	if (bIsDead)
	{
		return;
	}

	// At the desk the view is through a security camera, so there is nothing to aim at. E stands up.
	if (IsAtDesk())
	{
		CurrentDesk->ExitCameras();
		CurrentDesk.Reset();
		return;
	}

	AActor* Target = FindInteractable();
	if (!Target)
	{
		return;
	}

	SetAiming(false);
	CurrentInteractable = Target;
	ISecurityInteractable::Execute_Interact(Target, this);

	if (ASecurityDesk* Desk = Cast<ASecurityDesk>(Target); Desk && Desk->IsViewedBy(this))
	{
		CurrentDesk = Desk;
	}
}

void AGuardCharacter::StopInteract()
{
	if (AActor* Target = CurrentInteractable.Get())
	{
		ISecurityInteractable::Execute_StopInteract(Target, this);
	}
	CurrentInteractable.Reset();
}

bool AGuardCharacter::IsAtDesk() const
{
	// Ask the desk, because a blackout can end the viewing without the guard doing anything.
	return CurrentDesk.IsValid() && CurrentDesk->IsViewedBy(this);
}

// --- Weapons ---

void AGuardCharacter::SpawnWeapons()
{
	FActorSpawnParameters Params;
	Params.Owner = this;
	Params.Instigator = this; // Enemies can then see who shot them.
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

	for (const TSubclassOf<AWeapon>& WeaponClass : WeaponClasses)
	{
		AWeapon* Weapon = WeaponClass ? GetWorld()->SpawnActor<AWeapon>(WeaponClass, GetActorTransform(), Params) : nullptr;
		if (Weapon)
		{
			Weapon->AttachToComponent(GetMesh(), FAttachmentTransformRules::SnapToTargetNotIncludingScale, WeaponSocket);
			Weapon->SetActorRelativeRotation(WeaponRotation);
			Weapon->SetActorHiddenInGame(true);
		}
		Weapons.Add(Weapon); // Also when empty, so key 2 is always the second weapon.
	}
	if (Weapons.Num() > 0)
	{
		EquippedIndex = 0;
	}
}

AWeapon* AGuardCharacter::GetEquippedWeapon() const
{
	return Weapons.IsValidIndex(EquippedIndex) ? Weapons[EquippedIndex].Get() : nullptr;
}

void AGuardCharacter::EquipWeapon(int32 Index)
{
	if (bIsDead || IsAtDesk() || !Weapons.IsValidIndex(Index) || !Weapons[Index])
	{
		return;
	}
	if (AWeapon* Old = GetEquippedWeapon(); Old && Index != EquippedIndex)
	{
		Old->CancelReload();
		Old->SetActorHiddenInGame(true);
	}
	EquippedIndex = Index;
	SecondsSinceAiming = 0.f;
	SetHolstered(false);
}

void AGuardCharacter::SetHolstered(bool bNewHolstered)
{
	bHolstered = bNewHolstered;
	if (AWeapon* Weapon = GetEquippedWeapon())
	{
		Weapon->SetActorHiddenInGame(bHolstered);
	}
}

bool AGuardCharacter::CanFire() const
{
	const AWeapon* Weapon = GetEquippedWeapon();
	return Weapon && bIsAiming && !bIsDead && !IsAtDesk() && Weapon->CanFire();
}

void AGuardCharacter::Fire()
{
	AWeapon* Weapon = GetEquippedWeapon();
	if (CanFire())
	{
		// Shoot where the middle of the screen points. Start level with the guard, not at the camera,
		// or a shot could hit something that stands between the camera and the guard's back.
		const FVector Direction = GetControlRotation().Vector();
		const FVector Start = Camera->GetComponentLocation() + Direction * CameraArm->TargetArmLength;
		Weapon->Fire(Start, Direction);
	}
	else if (Weapon && bIsAiming && Weapon->AmmoInMagazine == 0)
	{
		Weapon->StartReload(); // Pulling the trigger on an empty gun reloads it.
	}
}

void AGuardCharacter::Reload()
{
	if (AWeapon* Weapon = GetEquippedWeapon(); Weapon && !bIsDead && !IsAtDesk())
	{
		SetHolstered(false);
		SecondsSinceAiming = 0.f;
		Weapon->StartReload();
	}
}

// --- Health ---

float AGuardCharacter::TakeDamage(float Damage, const FDamageEvent& DamageEvent, AController* EventInstigator, AActor* DamageCauser)
{
	const float Taken = Super::TakeDamage(Damage, DamageEvent, EventInstigator, DamageCauser);
	if (bIsDead || Taken <= 0.f)
	{
		return 0.f;
	}

	// Being hit while watching the cameras throws you out of them, so you can fight back.
	if (IsAtDesk())
	{
		CurrentDesk->ExitCameras();
	}

	Health = FMath::Max(0.f, Health - Taken);
	OnHealthChanged.Broadcast(Health, MaxHealth);
	if (Health <= 0.f)
	{
		Die();
	}
	return Taken;
}

void AGuardCharacter::Die()
{
	SetAiming(false);
	StopInteract();
	bIsDead = true;

	GetCharacterMovement()->DisableMovement();
	if (APlayerController* PlayerController = GetController<APlayerController>())
	{
		DisableInput(PlayerController);
	}

	// Let the body fall with physics (a "ragdoll"). Only possible when the mesh has a physics asset.
	if (GetMesh()->GetPhysicsAsset())
	{
		GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		GetMesh()->SetCollisionProfileName(TEXT("Ragdoll"));
		GetMesh()->SetSimulatePhysics(true);
	}

	ReceiveDied();
	OnDied.Broadcast();
}
