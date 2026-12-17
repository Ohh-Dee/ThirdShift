// Third Shift

#include "GuardCharacter.h"
#include "BodyPartsComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/TextBlock.h"
#include "Components/WidgetComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "GuardHUDWidget.h"
#include "InputActionValue.h"
#include "InputMappingContext.h"
#include "Kismet/GameplayStatics.h"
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
	// These give the guard some weight: he needs a moment to start and to stop. The numbers are BP_Guard's.
	GetCharacterMovement()->RotationRate = FRotator(0.f, 200.f, 0.f);
	GetCharacterMovement()->MaxAcceleration = 900.f;
	GetCharacterMovement()->GroundFriction = 4.f;
	GetCharacterMovement()->BrakingFrictionFactor = 1.5f;
	GetCharacterMovement()->BrakingDecelerationWalking = 900.f;
	GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;

	CameraArm = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraArm"));
	CameraArm->SetupAttachment(RootComponent);
	CameraArm->TargetArmLength = DefaultArmLength;
	CameraArm->TargetOffset = FVector(0.f, 0.f, CameraHeight);
	CameraArm->SocketOffset = FVector(0.f, ShoulderOffset, 0.f); // Over the right shoulder.
	CameraArm->bUsePawnControlRotation = true;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(CameraArm, USpringArmComponent::SocketName);
	Camera->bUsePawnControlRotation = false;

	AmmoWidget = CreateDefaultSubobject<UWidgetComponent>(TEXT("AmmoWidget"));
	AmmoWidget->SetupAttachment(RootComponent);
	AmmoWidget->SetWidgetSpace(EWidgetSpace::Screen); // Always the same size and facing the player.
	AmmoWidget->SetDrawSize(FVector2D(500.f, 500.f));
	AmmoWidget->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	AmmoWidget->SetVisibility(false);

	BodyParts = CreateDefaultSubobject<UBodyPartsComponent>(TEXT("BodyParts"));

	// It hangs in front of the chest. On the camera it would throw the guard's own shadow over everything.
	Flashlight = CreateDefaultSubobject<USpotLightComponent>(TEXT("Flashlight"));
	Flashlight->SetupAttachment(RootComponent);
	Flashlight->SetRelativeLocation(FVector(35.f, 0.f, 45.f));
	Flashlight->SetIntensity(FlashlightBrightness);
	Flashlight->SetAttenuationRadius(5000.f);
	Flashlight->SetInnerConeAngle(11.f);
	Flashlight->SetOuterConeAngle(30.f);
	Flashlight->SetLightColor(FLinearColor(1.f, 0.93f, 0.8f));
	Flashlight->SetVolumetricScatteringIntensity(0.5f);
	Flashlight->SetVisibility(false);

	HUDClass = UGuardHUDWidget::StaticClass();
}

void AGuardCharacter::BeginPlay()
{
	Super::BeginPlay();
	Health = MaxHealth;
	ShoulderRoom = ShoulderOffset;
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
	if (LocalPlayer && ReticleClass && !Reticle)
	{
		Reticle = CreateWidget<UUserWidget>(GetController<APlayerController>(), ReticleClass);
		Reticle->AddToViewport();
		Reticle->SetVisibility(ESlateVisibility::Hidden);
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
	if (SwitchShoulderAction)
	{
		Input->BindAction(SwitchShoulderAction, ETriggerEvent::Started, this, &AGuardCharacter::SwitchShoulder);
	}
	if (FlashlightAction)
	{
		Input->BindAction(FlashlightAction, ETriggerEvent::Started, this, &AGuardCharacter::ToggleFlashlight);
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
	if (Reticle)
	{
		Reticle->SetVisibility(bIsAiming ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Hidden);
	}
}

void AGuardCharacter::SwitchShoulder()
{
	if (!bIsDead && !IsAtDesk())
	{
		bLeftShoulder = !bLeftShoulder;
	}
}

void AGuardCharacter::UpdateMoveSpeed()
{
	GetCharacterMovement()->MaxWalkSpeed = bIsAiming ? AimWalkSpeed : (bWantsToSprint ? SprintSpeed : WalkSpeed);
}

void AGuardCharacter::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	UpdateCamera(DeltaTime);
	UpdateAmmoWidget();
	UpdateSprintNoise(DeltaTime);

	const AWeapon* Weapon = GetEquippedWeapon();
	SecondsSinceAiming = bIsAiming || (Weapon && Weapon->IsReloading()) ? 0.f : SecondsSinceAiming + DeltaTime;
	if (!bHolstered && SecondsSinceAiming > HolsterDelay)
	{
		SetHolstered(true);
	}
}

void AGuardCharacter::ShowMessage(const FText& NewMessage, float Seconds)
{
	Message = NewMessage;
	MessageEnd = GetWorld()->GetTimeSeconds() + Seconds;
}

FText AGuardCharacter::GetMessageText() const
{
	return GetWorld()->GetTimeSeconds() < MessageEnd ? Message : FText::GetEmpty();
}

void AGuardCharacter::ToggleFlashlight()
{
	if (!bIsDead)
	{
		Flashlight->ToggleVisibility();
		UGameplayStatics::PlaySoundAtLocation(this, FlashlightSound, GetActorLocation());
	}
}

void AGuardCharacter::UpdateFlashlight(float DeltaTime)
{
	Flashlight->SetWorldRotation(GetBaseAimRotation());
	if (!Flashlight->IsVisible())
	{
		return;
	}
	// Light gets four times as strong at half the distance. Eyes get used to that, this camera does not. So measure, and dim.
	const FVector Start = Flashlight->GetComponentLocation();
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(Flashlight), false, this);
	const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, Start, Start + Flashlight->GetForwardVector() * 700.f, ECC_Visibility, Params);
	const float Share = FMath::Clamp(FMath::Pow((bHit ? Hit.Distance : 700.f) / 700.f, 1.4f), 0.05f, 1.f);
	Flashlight->SetIntensity(FMath::FInterpTo(Flashlight->Intensity, FlashlightBrightness * Share, DeltaTime, 10.f));
}

void AGuardCharacter::UpdateCamera(float DeltaTime)
{
	UpdateFlashlight(DeltaTime);

	// These two numbers run from 0 to 1 and back, like the timelines in BP_Guard.
	AimAlpha = FMath::FInterpConstantTo(AimAlpha, bIsAiming ? 1.f : 0.f, DeltaTime, 1.f / AimZoomTime);
	ShoulderAlpha = FMath::FInterpConstantTo(ShoulderAlpha, bLeftShoulder ? 1.f : 0.f, DeltaTime, 1.f / ShoulderSwitchTime);

	CameraArm->TargetArmLength = FMath::Lerp(DefaultArmLength, AimArmLength, AimAlpha);
	Camera->SetFieldOfView(FMath::Lerp(DefaultFOV, AimFOV, AimAlpha));

	// SmoothStep starts and ends slowly, so the camera does not jerk.
	const float Side = FMath::Lerp(1.f, -1.f, FMath::SmoothStep(0.f, 1.f, ShoulderAlpha));
	CameraArm->TargetOffset = FVector(0.f, 0.f, CameraHeight);
	// Make room quickly, go back slowly. Without this the camera hits every door frame and jumps forward.
	const float Room = FindShoulderRoom(Side < 0.f ? -1.f : 1.f, CameraArm->TargetArmLength);
	ShoulderRoom = FMath::FInterpConstantTo(ShoulderRoom, Room, DeltaTime, Room < ShoulderRoom ? 220.f : 90.f);
	CameraArm->SocketOffset = FVector(0.f, Side * ShoulderRoom, 0.f);
}

float AGuardCharacter::FindShoulderRoom(float Side, float ArmLength) const
{
	FCollisionQueryParams Params(SCENE_QUERY_STAT(ShoulderRoom), false, this);
	const FCollisionShape Probe = FCollisionShape::MakeSphere(CameraArm->ProbeSize + CameraMargin);
	const FVector Start = GetActorLocation() + FVector(0.f, 0.f, CameraHeight);
	const FRotator View = CameraArm->GetTargetRotation();

	// First beside the guard: that notices a door frame before the camera gets there.
	float Beside = ShoulderOffset;
	FHitResult Hit;
	if (GetWorld()->SweepSingleByChannel(Hit, Start, Start + View.RotateVector(FVector(0.f, Side * ShoulderOffset, 0.f)), FQuat::Identity, ECC_Camera, Probe, Params))
	{
		Beside = Hit.bStartPenetrating ? 0.f : Hit.Distance;
	}
	// Then the way back to the camera itself.
	for (float Offset = Beside; Offset >= 0.f; Offset -= 5.f)
	{
		if (!GetWorld()->SweepTestByChannel(Start, Start + View.RotateVector(FVector(-ArmLength, Side * Offset, 0.f)), FQuat::Identity, ECC_Camera, Probe, Params))
		{
			return Offset;
		}
	}
	return Beside; // A wall right behind the guard. Sliding sideways does not help, the arm gets shorter by itself.
}

void AGuardCharacter::UpdateAmmoWidget()
{
	const AWeapon* Weapon = GetEquippedWeapon();
	const bool bShow = Weapon && !bIsDead && !IsAtDesk() && (bIsAiming || Weapon->IsReloading());
	AmmoWidget->SetVisibility(bShow);
	if (!bShow)
	{
		return;
	}

	const UUserWidget* Widget = AmmoWidget->GetUserWidgetObject();
	UTextBlock* Text = Widget ? Cast<UTextBlock>(Widget->GetWidgetFromName(TEXT("AmmoText"))) : nullptr;
	if (!Text)
	{
		return;
	}
	Text->SetText(FText::Format(NSLOCTEXT("Guard", "Ammo", "{0}/{1}"), Weapon->AmmoInMagazine, Weapon->ReserveAmmo));

	// The widget is 500 x 500 pixels, and the letters are only a small part of it: the top left corner of the text box.
	// Look up where, and hang the widget so that the letters themselves are next to the muzzle. They stand on the free
	// side of the gun, away from the guard's body.
	Text->SetJustification(ETextJustify::Left);
	const FGeometry& Whole = Widget->GetCachedGeometry();
	const FGeometry& Box = Text->GetCachedGeometry();
	const FVector2D WholeSize = Whole.GetLocalSize();
	const FVector2D Letters = Text->GetDesiredSize();
	if (WholeSize.X < 1.0 || Letters.X < 1.0)
	{
		return; // Not drawn yet. The next frame knows.
	}
	const float Side = bLeftShoulder ? -1.f : 1.f; // Over the right shoulder, the guard is on the left and the right is free.
	const FVector2D LettersMiddle = Whole.AbsoluteToLocal(Box.LocalToAbsolute(Letters / 2.0));
	const FVector2D Wanted(Side * (AmmoCounterOffset.X + Letters.X / 2.0), AmmoCounterOffset.Y);
	AmmoWidget->SetPivot((LettersMiddle - Wanted) / WholeSize);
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
		Weapons.Add(Weapon); // Also when empty, so key 2 is always the second weapon.
	}
	if (Weapons.Num() > 0)
	{
		EquippedIndex = 0;
	}
	AttachWeapons();
}

void AGuardCharacter::AttachWeapons()
{
	for (int32 i = 0; i < Weapons.Num(); ++i)
	{
		if (Weapons[i])
		{
			Weapons[i]->AttachTo(GetMesh(), i == EquippedIndex && !bHolstered);
		}
	}
	if (const AWeapon* Weapon = GetEquippedWeapon())
	{
		AmmoWidget->AttachToComponent(Weapon->Mesh, FAttachmentTransformRules(EAttachmentRule::SnapToTarget, EAttachmentRule::SnapToTarget, EAttachmentRule::KeepWorld, false), TEXT("Muzzle"));
	}
}

bool AGuardCharacter::NeedsAmmo() const
{
	return Weapons.ContainsByPredicate([](const AWeapon* Weapon) { return Weapon && Weapon->ReserveAmmo < Weapon->Data.MaxReserve; });
}

bool AGuardCharacter::RefillReserveAmmo()
{
	const bool bNeeded = NeedsAmmo();
	for (AWeapon* Weapon : Weapons)
	{
		if (Weapon)
		{
			Weapon->AddReserveAmmo(Weapon->Data.MaxReserve);
		}
	}
	return bNeeded;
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
	// Finish reloading first, as in BP_Guard.
	if (const AWeapon* Old = GetEquippedWeapon(); Old && Old->IsReloading())
	{
		return;
	}
	EquippedIndex = Index;
	SecondsSinceAiming = 0.f;
	SetHolstered(false);
}

void AGuardCharacter::SetHolstered(bool bNewHolstered)
{
	bHolstered = bNewHolstered;
	AttachWeapons();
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
