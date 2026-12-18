// Third Shift

#include "GuardCharacter.h"
#include "AnimationRuntime.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimSequenceBase.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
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
#include "ThirdShiftSettings.h"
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
	// These give the guard weight (Oscar, 2026-12-17: "plant feet, lean into turns, slow down naturally"). He needs a moment to
	// get going and to stop, he carries his speed into a turn instead of changing direction at once, and he turns his body
	// slower the faster he runs (see UpdateLean). Was 200 / 900 / 4 / 1.5 / 900, the numbers of BP_Guard. Braking and grip stay as they
	// were: with less of them he scraped along door frames (the doorway test).
	GetCharacterMovement()->RotationRate = FRotator(0.f, WalkTurnRate, 0.f);
	GetCharacterMovement()->MaxAcceleration = 750.f;
	GetCharacterMovement()->GroundFriction = 4.f;     // Less grip made him scrape along door frames.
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

	// The light moves every frame (see UpdateFlashlight), so where it starts here does not matter.
	Flashlight = CreateDefaultSubobject<USpotLightComponent>(TEXT("Flashlight"));
	Flashlight->SetupAttachment(RootComponent);
	Flashlight->SetUsingAbsoluteLocation(true);
	Flashlight->SetUsingAbsoluteRotation(true);
	Flashlight->SetSourceRadius(4.f);       // A lamp, not a point: softer shadow edges.
	Flashlight->SetIntensity(FlashlightBrightness);
	Flashlight->SetAttenuationRadius(5000.f);
	Flashlight->SetInnerConeAngle(11.f);
	Flashlight->SetOuterConeAngle(30.f);
	Flashlight->SetLightColor(FLinearColor(1.f, 0.93f, 0.8f));
	Flashlight->SetVolumetricScatteringIntensity(0.5f);
	Flashlight->SetVisibility(false);

	FlashlightBeam = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("FlashlightBeam"));
	FlashlightBeam->SetupAttachment(RootComponent);
	FlashlightBeam->SetUsingAbsoluteLocation(true);
	FlashlightBeam->SetUsingAbsoluteRotation(true);
	FlashlightBeam->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	FlashlightBeam->SetCastShadow(false);
	FlashlightBeam->SetVisibility(false);

	Breathing = CreateDefaultSubobject<UAudioComponent>(TEXT("Breathing"));
	Breathing->SetupAttachment(RootComponent);
	Breathing->SetAutoActivate(false);

	Heartbeat = CreateDefaultSubobject<UAudioComponent>(TEXT("Heartbeat"));
	Heartbeat->SetupAttachment(RootComponent);
	Heartbeat->SetAutoActivate(false);
	Heartbeat->bAllowSpatialization = false; // It is his own heart: in your head, not somewhere in the room.

	// A small hop: he is a guard, not an athlete. Most obstacles are taken by vaulting.
	GetCharacterMovement()->JumpZVelocity = 450.f;
	// Walk up snow drifts and dirt hills (the default is 44.8 degrees), and over curbs and roots without jumping.
	GetCharacterMovement()->SetWalkableFloorAngle(52.f);
	GetCharacterMovement()->MaxStepHeight = 50.f;
	GetCharacterMovement()->AirControl = 0.3f;

	HUDClass = UGuardHUDWidget::StaticClass();
}

void AGuardCharacter::BeginPlay()
{
	Super::BeginPlay();
	Health = MaxHealth;
	ShoulderRoom = ShoulderOffset;
	UpdateMoveSpeed();
	SpawnWeapons();

	// Where the lamp sits, as seen from its bone. Then it follows the bone in every animation.
	if (const USkinnedAsset* Body = GetMesh()->GetSkinnedAsset())
	{
		const FReferenceSkeleton& Bones = Body->GetRefSkeleton();
		const int32 Index = Bones.FindBoneIndex(ChestLampBone);
		if (Index != INDEX_NONE)
		{
			LampFromBone = FAnimationRuntime::GetComponentSpaceTransformRefPose(Bones, Index).InverseTransformPosition(ChestLampPosition);
		}
	}
	const int32 Lens = GetMesh()->GetMaterialIndex(TEXT("LampLens"));
	LampLens = Lens != INDEX_NONE ? GetMesh()->CreateDynamicMaterialInstance(Lens) : nullptr;
	SetLampGlow(false);
	LightRotation = GetActorRotation();
}

// --- Input ---

void AGuardCharacter::PawnClientRestart()
{
	Super::PawnClientRestart();

	// Runs when a player takes control of this guard. Switch on their keys (with the ones they chose in the settings).
	const APlayerController* PlayerController = GetController<APlayerController>();
	const ULocalPlayer* LocalPlayer = PlayerController ? PlayerController->GetLocalPlayer() : nullptr;
	ApplySettings();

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
		// Remember whether the button is held, for guns that keep firing (see Tick).
		Input->BindActionValueLambda(FireAction, ETriggerEvent::Started, [this](const FInputActionValue&) { bFireHeld = true; });
		Input->BindActionValueLambda(FireAction, ETriggerEvent::Completed, [this](const FInputActionValue&) { bFireHeld = false; });
		Input->BindActionValueLambda(FireAction, ETriggerEvent::Canceled, [this](const FInputActionValue&) { bFireHeld = false; });
	}
	if (ReloadAction)
	{
		Input->BindAction(ReloadAction, ETriggerEvent::Started, this, &AGuardCharacter::Reload);
	}
	if (SwitchShoulderAction)
	{
		Input->BindAction(SwitchShoulderAction, ETriggerEvent::Started, this, &AGuardCharacter::SwitchShoulder);
	}
	if (JumpAction)
	{
		Input->BindAction(JumpAction, ETriggerEvent::Started, this, &AGuardCharacter::JumpOrVault);
		Input->BindAction(JumpAction, ETriggerEvent::Completed, this, &ACharacter::StopJumping);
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
	if (IsVaulting())
	{
		return;
	}
	const FVector2D Input = Value.Get<FVector2D>(); // X = right, Y = forward

	// "Forward" means where the camera looks, but flat. Otherwise looking down would walk into the floor.
	const FRotator Yaw(0.f, GetControlRotation().Yaw, 0.f);
	AddMovementInput(Yaw.RotateVector(FVector::ForwardVector), Input.Y);
	AddMovementInput(Yaw.RotateVector(FVector::RightVector), Input.X);
}

void AGuardCharacter::Look(const FInputActionValue& Value)
{
	const FVector2D Input = Value.Get<FVector2D>() * LookSensitivity;
	AddControllerYawInput(Input.X);
	AddControllerPitchInput(bInvertLook ? -Input.Y : Input.Y);
}

void AGuardCharacter::ApplySettings()
{
	UThirdShiftSettings* Settings = UThirdShiftSettings::Get();
	LookSensitivity = FMath::Clamp(Settings->LookSensitivity, 0.1f, 5.f);
	bInvertLook = Settings->bInvertY;
	// Aiming zooms in by the same amount as before (90 -> 70).
	const float Zoom = DefaultFOV - AimFOV;
	DefaultFOV = FMath::Clamp(Settings->FieldOfView, 60.f, 120.f);
	AimFOV = DefaultFOV - Zoom;

	const APlayerController* PlayerController = GetController<APlayerController>();
	const ULocalPlayer* LocalPlayer = PlayerController ? PlayerController->GetLocalPlayer() : nullptr;
	UEnhancedInputLocalPlayerSubsystem* Input = LocalPlayer ? LocalPlayer->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>() : nullptr;
	if (!Input)
	{
		return;
	}
	for (const UInputMappingContext* Old : ActiveContexts)
	{
		Input->RemoveMappingContext(Old);
	}
	ActiveContexts.Reset();
	for (const UInputMappingContext* Context : MappingContexts)
	{
		if (const UInputMappingContext* Used = Settings->WithPlayerKeys(Context))
		{
			Input->AddMappingContext(Used, 0);
			ActiveContexts.Add(Used);
		}
	}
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

	UpdateVault(DeltaTime);
	UpdateBreathing(DeltaTime);
	UpdateHeartbeat(DeltaTime);
	UpdateLean(DeltaTime);
	if (bFireHeld)
	{
		if (const AWeapon* Weapon = GetEquippedWeapon(); Weapon && Weapon->Data.bAutomatic && Weapon->AmmoInMagazine > 0)
		{
			Fire(); // Fire waits for the gun's FireDelay by itself.
		}
	}
	UpdateCamera(DeltaTime);
	UpdateJumpScare(DeltaTime);
	UpdateAmmoWidget();
	UpdateSprintNoise(DeltaTime);
	UpdateFootsteps(DeltaTime);
	UpdateHurt(DeltaTime);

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

bool AGuardCharacter::IsFlashlightOn() const
{
	return Flashlight->IsVisible();
}

void AGuardCharacter::ToggleFlashlight()
{
	if (!bIsDead)
	{
		const bool bOn = !Flashlight->IsVisible();
		Flashlight->SetVisibility(bOn);
		FlashlightBeam->SetVisibility(bOn);
		SetLampGlow(bOn);
		UGameplayStatics::PlaySoundAtLocation(this, FlashlightSound, GetActorLocation());
	}
}

void AGuardCharacter::SetLampGlow(bool bOn)
{
	if (LampLens)
	{
		LampLens->SetScalarParameterValue(TEXT("Glow"), bOn ? 60.f : 0.f);
	}
}

FVector AGuardCharacter::GetChestLampLocation() const
{
	if (LampFromBone.IsZero() || GetMesh()->GetBoneIndex(ChestLampBone) == INDEX_NONE)
	{
		return GetActorLocation() + GetActorRotation().RotateVector(FVector(20.f, -10.f, 50.f)); // A body without the bone.
	}
	return GetMesh()->GetSocketTransform(ChestLampBone).TransformPosition(LampFromBone);
}

void AGuardCharacter::UpdateFlashlight(float DeltaTime)
{
	// The lamp is fixed to his chest, so it mainly points where his body faces. The camera may pull it a bit to the side,
	// and up or down, but only while it looks more or less the same way as he does: behind him it would shine into his back.
	const FRotator Body = GetActorRotation();
	const FRotator View = GetControlRotation();
	const float Away = FRotator::NormalizeAxis(View.Yaw - Body.Yaw);
	const float Pitch = FMath::Clamp(FRotator::NormalizeAxis(View.Pitch), -50.f, 35.f) * FMath::Max(0.f, FMath::Cos(FMath::DegreesToRadians(Away)));
	const FRotator Wanted(Pitch, Body.Yaw + FMath::Clamp(Away, -FlashlightTurnLimit, FlashlightTurnLimit), 0.f);
	LightRotation = FMath::RInterpTo(LightRotation, Wanted, DeltaTime, 12.f);

	const FVector Lamp = GetChestLampLocation();
	const FVector Ahead = LightRotation.Vector();
	FlashlightBeam->SetWorldLocationAndRotation(Lamp, LightRotation);
	if (!Flashlight->IsVisible())
	{
		return;
	}

	FCollisionQueryParams Params(SCENE_QUERY_STAT(Flashlight), false, this);
	TArray<AActor*> Attached; // The gun in his hands is not a wall.
	GetAttachedActors(Attached);
	Params.AddIgnoredActors(Attached);
	FHitResult Hit;
	float Reach = FlashlightReach;
	if (GetWorld()->LineTraceSingleByChannel(Hit, Lamp, Lamp + Ahead * (FlashlightReach + 25.f), ECC_Visibility, Params))
	{
		Reach = FMath::Max(0.f, Hit.Distance - 25.f);
	}
	Flashlight->SetWorldLocationAndRotation(Lamp + Ahead * Reach, LightRotation);

	// Light gets four times as strong at half the distance. Eyes get used to that, this camera does not. So measure, and dim.
	const FVector Start = Flashlight->GetComponentLocation();
	const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, Start, Start + Flashlight->GetForwardVector() * 700.f, ECC_Visibility, Params);
	const float Share = FMath::Clamp(FMath::Pow((bHit ? Hit.Distance : 700.f) / 700.f, 1.4f), 0.05f, 1.f);
	Flashlight->SetIntensity(FMath::FInterpTo(Flashlight->Intensity, FlashlightBrightness * Share, DeltaTime, 10.f));
}

// --- Jumping and vaulting ---

void AGuardCharacter::JumpOrVault()
{
	if (bIsDead || IsAtDesk() || IsVaulting() || GetCharacterMovement()->IsFalling())
	{
		return;
	}
	if (!TryVault())
	{
		Jump();
		UGameplayStatics::PlaySoundAtLocation(this, JumpSound, GetActorLocation());
	}
}

bool AGuardCharacter::TryVault()
{
	const float Radius = GetCapsuleComponent()->GetScaledCapsuleRadius();
	const float Half = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Feet = GetActorLocation() - FVector(0.f, 0.f, Half);
	// Forward is where he walks, or where he faces when he stands still.
	FVector Forward = GetVelocity().GetSafeNormal2D();
	if (Forward.IsNearlyZero())
	{
		Forward = GetActorForwardVector().GetSafeNormal2D();
	}
	FCollisionQueryParams Params(SCENE_QUERY_STAT(Vault), false, this);
	TArray<AActor*> Attached;
	GetAttachedActors(Attached);
	Params.AddIgnoredActors(Attached);
	UWorld* World = GetWorld();

	// 1. Is there something in front of his knees?
	FHitResult Wall;
	const FVector Knee = Feet + FVector(0.f, 0.f, VaultMinHeight + 5.f);
	if (!World->SweepSingleByChannel(Wall, Knee, Knee + Forward * VaultReach, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(10.f), Params)
		|| Cast<APawn>(Wall.GetActor()))
	{
		return false;
	}

	// 2. How high is it? Feel for its top just behind the front edge, from above.
	const FVector Edge = Wall.ImpactPoint + Forward * 20.f;
	FHitResult Top;
	const FVector Above(Edge.X, Edge.Y, Feet.Z + FMath::Max(VaultMaxHeight, ClimbMaxHeight) + 20.f);
	if (!World->SweepSingleByChannel(Top, Above, FVector(Edge.X, Edge.Y, Feet.Z), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(8.f), Params)
		|| Top.bStartPenetrating)
	{
		return false;
	}
	const float Height = Top.ImpactPoint.Z - Feet.Z;
	if (Height < VaultMinHeight || Height > FMath::Max(VaultMaxHeight, ClimbMaxHeight))
	{
		return false;
	}
	// Higher than a vault: a climb. He can only end up on top, and needs room above his head to pull himself up.
	const bool bClimb = Height > VaultMaxHeight;

	// 3. Over it (a fence, a log) if there is floor behind it, or else onto it (a crate, a rock).
	const FCollisionShape Body = FCollisionShape::MakeCapsule(Radius, Half);
	const float Arc = Top.ImpactPoint.Z + Half + 12.f;
	auto Fits = [&](const FVector& Spot) { return !World->OverlapBlockingTestByChannel(Spot, FQuat::Identity, ECC_Pawn, Body, Params); };
	auto FloorAt = [&](const FVector& Spot, FVector& Out)
	{
		FHitResult Floor;
		if (World->LineTraceSingleByChannel(Floor, FVector(Spot.X, Spot.Y, Arc), FVector(Spot.X, Spot.Y, Feet.Z - VaultMaxHeight), ECC_Pawn, Params)
			&& Floor.ImpactNormal.Z > 0.7f)
		{
			Out = Floor.ImpactPoint + FVector(0.f, 0.f, Half + 2.f);
			return true;
		}
		return false;
	};
	FVector Land;
	bool bFound = false;
	if (bClimb && !Fits(FVector(GetActorLocation().X, GetActorLocation().Y, Arc)))
	{
		return false;
	}
	for (float Beyond = 70.f; Beyond <= 130.f && !bFound && !bClimb; Beyond += 30.f)
	{
		FVector Spot = Wall.ImpactPoint + Forward * (Beyond + Radius);
		bFound = FloorAt(Spot, Land) && Land.Z < Arc && Fits(Land)
			&& !World->SweepTestByChannel(FVector(GetActorLocation().X, GetActorLocation().Y, Arc), FVector(Land.X, Land.Y, Arc), FQuat::Identity, ECC_Pawn, Body, Params);
	}
	if (!bFound)
	{
		bFound = FloorAt(Edge + Forward * (Radius - 5.f), Land) && Fits(Land);
	}
	if (!bFound)
	{
		return false;
	}

	VaultStart = GetActorLocation();
	VaultEnd = Land;
	VaultTop = Arc;
	bClimbing = bClimb;
	VaultDuration = bClimb ? ClimbTime : VaultTime;
	VaultLeft = VaultDuration;
	LedgeEdge = FVector(Wall.ImpactPoint.X, Wall.ImpactPoint.Y, Top.ImpactPoint.Z);
	LedgeSide = FVector::CrossProduct(FVector::UpVector, Forward);
	SetAiming(false);
	SetActorRotation(Forward.Rotation());
	GetCharacterMovement()->SetMovementMode(MOVE_Flying); // We move him ourselves, along the arc.
	GetCharacterMovement()->StopMovementImmediately();
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Ignore);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Ignore);
	UAnimSequenceBase* Moves = bClimb && ClimbAnimation ? ClimbAnimation.Get() : VaultAnimation.Get();
	if (UAnimInstance* Animation = GetMesh()->GetAnimInstance(); Animation && Moves)
	{
		Animation->PlaySlotAnimationAsDynamicMontage(Moves, TEXT("DefaultSlot"), 0.1f, 0.2f, Moves->GetPlayLength() / VaultDuration);
	}
	UGameplayStatics::PlaySoundAtLocation(this, JumpSound, GetActorLocation());
	return true;
}

void AGuardCharacter::UpdateVault(float DeltaTime)
{
	if (VaultLeft <= 0.f)
	{
		return;
	}
	VaultLeft = FMath::Max(0.f, VaultLeft - DeltaTime);
	const float T = 1.f - VaultLeft / VaultDuration;
	FVector Spot;
	if (bClimbing)
	{
		// A climb: first straight up the wall until his middle is above the edge (hands on it, pulling), then forward onto it.
		const float Up = FMath::SmoothStep(0.f, 0.6f, T);
		const float Over = FMath::SmoothStep(0.45f, 1.f, T);
		Spot = FMath::Lerp(VaultStart, FVector(VaultEnd.X, VaultEnd.Y, VaultStart.Z), Over);
		Spot.Z = FMath::Lerp(VaultStart.Z, VaultTop, Up) + (VaultEnd.Z - VaultTop) * Over;
	}
	else
	{
		// Up quickly, over, and down: a sine bump on top of a straight line.
		const float Smooth = FMath::SmoothStep(0.f, 1.f, T);
		Spot = FMath::Lerp(VaultStart, VaultEnd, Smooth);
		const float Base = FMath::Lerp(VaultStart.Z, VaultEnd.Z, Smooth);
		Spot.Z = Base + (VaultTop - FMath::Lerp(VaultStart.Z, VaultEnd.Z, 0.5f)) * FMath::Sin(PI * FMath::Min(1.f, T * 1.15f));
	}
	SetActorLocation(Spot);
	if (VaultLeft <= 0.f)
	{
		SetActorLocation(VaultEnd);
		GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
		GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
		GetCharacterMovement()->SetMovementMode(MOVE_Falling); // He finds the floor by himself.
		UGameplayStatics::PlaySoundAtLocation(this, LandSound, GetActorLocation());
	}
}

FVector AGuardCharacter::GetLedgeHand(bool bLeft) const
{
	// Shoulder-wide apart on the edge.
	return LedgeEdge + LedgeSide * (bLeft ? -22.f : 22.f);
}

float AGuardCharacter::GetLedgeHandAlpha() const
{
	if (!IsVaulting())
	{
		return 0.f;
	}
	// Reach for the edge at the start, hold on while going over, let go at the end.
	const float T = 1.f - VaultLeft / VaultDuration;
	return FMath::Clamp(FMath::Min(T / 0.15f, (0.8f - T) / 0.15f), 0.f, 1.f);
}

void AGuardCharacter::Landed(const FHitResult& Hit)
{
	Super::Landed(Hit);
	if (!IsVaulting())
	{
		UGameplayStatics::PlaySoundAtLocation(this, LandSound, GetActorLocation());
	}
}

// --- Weight: leaning ---

void AGuardCharacter::UpdateLean(float DeltaTime)
{
	if (BaseMeshRotation.IsIdentity())
	{
		BaseMeshRotation = GetMesh()->GetRelativeRotation().Quaternion();
	}
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	const float Speed = GetVelocity().Size2D();
	// Running fast, he cannot turn on the spot: the body turns slower.
	Movement->RotationRate.Yaw = FMath::GetMappedRangeValueClamped(FVector2D(WalkSpeed, SprintSpeed), FVector2D(WalkTurnRate, SprintTurnRate), Speed);

	FRotator Target = FRotator::ZeroRotator;
	if (!bIsDead && !bIsAiming && !IsVaulting() && !Movement->IsFalling() && DeltaTime > 0.f)
	{
		// Into a turn: like a runner, lean to the side he turns to, more the faster he goes.
		const float TurnRate = FMath::FindDeltaAngleDegrees(LastYaw, GetActorRotation().Yaw) / DeltaTime;
		Target.Roll = FMath::Clamp(TurnRate * Speed / SprintSpeed * TurnLean, -MaxLean, MaxLean);
		// Speeding up: lean forward. Braking: lean back and plant the feet.
		const FVector Velocity = GetVelocity();
		const float Forward = FVector::DotProduct((Velocity - LastVelocity) / DeltaTime, GetActorForwardVector());
		Target.Pitch = FMath::Clamp(-Forward * SpeedLean, -MaxLean * 0.6f, MaxLean * 0.6f);
	}
	LastYaw = GetActorRotation().Yaw;
	LastVelocity = GetVelocity();
	Lean = FMath::RInterpTo(Lean, Target, DeltaTime, 6.f);
	// The body tilts around the feet: its pivot is between them.
	GetMesh()->SetRelativeRotation(Lean.Quaternion() * BaseMeshRotation);
}

// --- Breathing ---

void AGuardCharacter::UpdateBreathing(float DeltaTime)
{
	const bool bRunning = IsSprinting() || IsVaulting();
	OutOfBreath = FMath::Clamp(OutOfBreath + DeltaTime / (bRunning ? SecondsToOutOfBreath : -SecondsToCalmDown), 0.f, 1.f);
	if (!Breathing->Sound || bIsDead)
	{
		Breathing->Stop();
		return;
	}
	// A second of running gives almost nothing; after a long run he pants. The volume then follows slowly, so the
	// breathing swells in and fades out instead of switching on and off.
	const float Target = FMath::SmoothStep(0.15f, 0.9f, OutOfBreath);
	BreathVolume = FMath::FInterpTo(BreathVolume, Target, DeltaTime, BreathFadeSpeed);
	if (BreathVolume > 0.02f && !Breathing->IsPlaying())
	{
		Breathing->Play(FMath::FRandRange(0.f, 3.f)); // Start somewhere in the loop, so it does not always begin the same.
	}
	else if (BreathVolume <= 0.02f && Target <= 0.f && Breathing->IsPlaying())
	{
		Breathing->Stop();
	}
	Breathing->SetVolumeMultiplier(BreathVolume);
	Breathing->SetPitchMultiplier(0.96f + 0.08f * OutOfBreath); // A real voice: only a little faster when he is tired.
}

void AGuardCharacter::UpdateHeartbeat(float DeltaTime)
{
	if (!Heartbeat->Sound || bIsDead)
	{
		Heartbeat->Stop(); // The flatline takes over.
		HeartbeatVolume = 0.f;
		return;
	}
	// 0 at HeartbeatBelow, 1 at zero health.
	const float Danger = HeartbeatBelow > 0.f ? FMath::Clamp(1.f - Health / (MaxHealth * HeartbeatBelow), 0.f, 1.f) : 0.f;
	const float Target = Danger > 0.f ? 0.35f + 0.65f * Danger : 0.f;
	HeartbeatVolume = FMath::FInterpTo(HeartbeatVolume, Target, DeltaTime, 1.5f);
	if (HeartbeatVolume > 0.02f && !Heartbeat->IsPlaying())
	{
		Heartbeat->Play();
	}
	else if (HeartbeatVolume <= 0.02f && Target <= 0.f && Heartbeat->IsPlaying())
	{
		Heartbeat->Stop();
	}
	Heartbeat->SetVolumeMultiplier(HeartbeatVolume);
	Heartbeat->SetPitchMultiplier(1.f + 0.3f * Danger); // A faster heart when it is worse.
}

float AGuardCharacter::Heal(float Amount)
{
	if (bIsDead || Amount <= 0.f)
	{
		return 0.f;
	}
	const float Healed = FMath::Min(Amount, MaxHealth - Health);
	if (Healed > 0.f)
	{
		Health += Healed;
		OnHealthChanged.Broadcast(Health, MaxHealth);
	}
	return Healed;
}

void AGuardCharacter::UpdateCamera(float DeltaTime)
{
	UpdateFlashlight(DeltaTime);
	if (ScareTime >= 0.f)
	{
		return; // The jump scare holds the camera.
	}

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

bool AGuardCharacter::IsOnSoftGround() const
{
	// What is under his feet? The floor's material name tells soft from hard.
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(Footstep), false, this);
	const FVector Feet = GetActorLocation() - FVector(0, 0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	if (!GetWorld()->LineTraceSingleByChannel(Hit, Feet + FVector(0, 0, 20), Feet - FVector(0, 0, 60), ECC_Visibility, Params) || !Hit.GetComponent())
	{
		return false;
	}
	const UMaterialInterface* Material = Hit.GetComponent()->GetMaterial(0);
	const FString Name = Material ? Material->GetName() : FString();
	for (const FString& Word : SoftGroundWords)
	{
		if (Name.Contains(Word))
		{
			return true;
		}
	}
	return false;
}

void AGuardCharacter::UpdateFootsteps(float DeltaTime)
{
	const UCharacterMovementComponent* Move = GetCharacterMovement();
	const float Speed = GetVelocity().Size2D();
	if (!Move->IsMovingOnGround() || Speed < 20.f)
	{
		// In the air or standing: the next step comes after half a stride, so the first one after stopping is quick.
		StepDistance = FMath::Min(StepDistance, StepLength.X * 0.5f);
		return;
	}
	// 0 at a slow walk, 1 at a full sprint. A longer stride when faster, so steps do not rattle like a drum.
	const float Fast = FMath::GetMappedRangeValueClamped(FVector2D(150.f, 600.f), FVector2D(0.f, 1.f), Speed);
	StepDistance += Speed * DeltaTime;
	if (StepDistance < FMath::Lerp(StepLength.X, StepLength.Y, Fast))
	{
		return;
	}
	StepDistance = 0.f;

	const bool bSoft = IsOnSoftGround();
	const FVector Feet = GetActorLocation() - FVector(0, 0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	const TArray<TObjectPtr<USoundBase>>& Steps = bSoft && SoftSteps.Num() ? SoftSteps : HardSteps;
	if (Steps.Num())
	{
		UGameplayStatics::PlaySoundAtLocation(this, Steps[FMath::RandRange(0, Steps.Num() - 1)], Feet,
			FMath::Lerp(StepVolume.X, StepVolume.Y, Fast), FMath::FRandRange(0.92f, 1.08f));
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
		AmmoWidget->AttachToComponent(Weapon->GetModel(), FAttachmentTransformRules(EAttachmentRule::SnapToTarget, EAttachmentRule::SnapToTarget, EAttachmentRule::KeepWorld, false), TEXT("Muzzle"));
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

bool AGuardCharacter::HasWeapon(TSubclassOf<AWeapon> WeaponClass) const
{
	return Weapons.ContainsByPredicate([WeaponClass](const AWeapon* Weapon) { return Weapon && Weapon->GetClass() == WeaponClass; });
}

int32 AGuardCharacter::CountWeapons() const
{
	return Weapons.FilterByPredicate([](const AWeapon* Weapon) { return Weapon != nullptr; }).Num();
}

bool AGuardCharacter::HasFreeSlot() const
{
	return CountWeapons() < MaxWeapons;
}

bool AGuardCharacter::GiveWeapon(TSubclassOf<AWeapon> WeaponClass)
{
	if (!WeaponClass || bIsDead)
	{
		return false;
	}
	if (HasWeapon(WeaponClass))
	{
		// Already carried: take its bullets.
		for (AWeapon* Weapon : Weapons)
		{
			if (Weapon && Weapon->GetClass() == WeaponClass)
			{
				Weapon->AddReserveAmmo(Weapon->Data.MaxReserve);
			}
		}
		return true;
	}
	int32 Slot = Weapons.IndexOfByKey(nullptr);
	if (Slot == INDEX_NONE)
	{
		if (Weapons.Num() >= MaxWeapons)
		{
			return false;
		}
		Slot = Weapons.Add(nullptr);
	}
	FActorSpawnParameters Params;
	Params.Owner = this;
	Params.Instigator = this;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Weapons[Slot] = GetWorld()->SpawnActor<AWeapon>(WeaponClass, GetActorTransform(), Params);
	if (const AWeapon* Old = GetEquippedWeapon(); Old && Old->IsReloading())
	{
		AttachWeapons();
	}
	else
	{
		EquippedIndex = Slot;
		SetHolstered(false);
	}
	return Weapons[Slot] != nullptr;
}

TSubclassOf<AWeapon> AGuardCharacter::TakeEquippedWeapon()
{
	AWeapon* Weapon = GetEquippedWeapon();
	if (!Weapon || Weapon->IsReloading() || CountWeapons() <= 1)
	{
		return nullptr; // Never leave him without a gun.
	}
	const TSubclassOf<AWeapon> Taken = Weapon->GetClass();
	Weapons[EquippedIndex] = nullptr;
	Weapon->Destroy();
	EquippedIndex = Weapons.IndexOfByPredicate([](const AWeapon* Other) { return Other != nullptr; });
	AttachWeapons();
	return Taken;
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

	if (Cast<APawn>(DamageCauser))
	{
		LastAttacker = DamageCauser; // Whoever lands the last hit gets the close-up.
	}
	Health = FMath::Max(0.f, Health - Taken);
	OnHealthChanged.Broadcast(Health, MaxHealth);
	if (Health <= 0.f)
	{
		Die();
		return Taken;
	}

	// He feels it: red at the screen's edges, a groan, and the view knocked up and to a random side.
	HurtFlash = 1.f;
	if (HurtSounds.Num())
	{
		UGameplayStatics::PlaySoundAtLocation(this, HurtSounds[FMath::RandRange(0, HurtSounds.Num() - 1)], GetActorLocation() + FVector(0, 0, 60));
	}
	JoltLeft = FRotator(HitJolt, HitJolt * FMath::FRandRange(-0.8f, 0.8f), 0.f);
	return Taken;
}

void AGuardCharacter::UpdateHurt(float DeltaTime)
{
	HurtFlash = FMath::Max(0.f, HurtFlash - DeltaTime / HurtFlashTime);
	AController* MyController = GetController();
	if (!MyController || JoltLeft.IsNearlyZero(0.01f))
	{
		JoltLeft = FRotator::ZeroRotator;
		return;
	}
	// Spread over HitJoltTime, so it is a quick push and not a jump from one frame to the next.
	const FRotator Now = JoltLeft * FMath::Min(1.f, DeltaTime / HitJoltTime * 3.f);
	JoltLeft -= Now;
	MyController->SetControlRotation(MyController->GetControlRotation() + Now);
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

	// The camera flies into the face of whoever did it. Without a killer (a test, a fall) there is no scare.
	Killer = LastAttacker;
	if (Killer.IsValid() && JumpScareTime > 0.f)
	{
		ScareTime = 0.f;
		ScareFrom = Camera->GetComponentLocation();
		Camera->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);
		Flashlight->SetVisibility(false);
		FlashlightBeam->SetVisibility(false);
		UGameplayStatics::PlaySound2D(this, JumpScareSound);
		if (APawn* Attacker = Cast<APawn>(Killer.Get()); Attacker && Attacker->GetController())
		{
			Attacker->GetController()->StopMovement();
		}
	}
	else
	{
		UGameplayStatics::PlaySound2D(this, FlatlineSound);
	}
	ReceiveDied();
	OnDied.Broadcast();
}

float AGuardCharacter::GetJumpScareLength() const
{
	return ScareTime >= 0.f ? JumpScareTime : 0.f;
}

void AGuardCharacter::UpdateJumpScare(float DeltaTime)
{
	if (ScareTime < 0.f || ScareTime > JumpScareTime + 5.f)
	{
		return;
	}
	ScareTime += DeltaTime;
	const AActor* Who = Killer.Get();
	if (!Who)
	{
		return;
	}
	// The face: the head bone of a character, or somewhere high on anything else.
	FVector Face = Who->GetActorLocation() + FVector(0.f, 0.f, 70.f);
	if (const ACharacter* Body = Cast<ACharacter>(Who); Body && Body->GetMesh()->GetBoneIndex(TEXT("head")) != INDEX_NONE)
	{
		Face = Body->GetMesh()->GetSocketLocation(TEXT("head")) + FVector(0.f, 0.f, 4.f);
	}
	FVector Front = (ScareFrom - Face).GetSafeNormal2D();
	if (Front.IsNearlyZero())
	{
		Front = Who->GetActorForwardVector();
	}
	// A fast lunge to right in front of the face, then it stays there and shakes.
	const float Lunge = FMath::InterpEaseOut(0.f, 1.f, FMath::Clamp(ScareTime / 0.22f, 0.f, 1.f), 3.f);
	const FVector Close = Face + Front * 34.f - FVector(0.f, 0.f, 3.f);
	const float Shake = 3.f * FMath::Exp(-ScareTime * 1.5f);
	const FVector Jitter(FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-1.f, 1.f));
	const FVector Spot = FMath::Lerp(ScareFrom, Close, Lunge) + Jitter * Shake * 0.4f;
	const FRotator Look = (Face - Spot).Rotation() + FRotator(Jitter.X, Jitter.Y, Jitter.Z * 2.f) * Shake;
	Camera->SetWorldLocationAndRotation(Spot, Look);
	Camera->SetFieldOfView(FMath::Lerp(DefaultFOV, 60.f, Lunge));

	if (ScareTime - DeltaTime < JumpScareTime && ScareTime >= JumpScareTime)
	{
		if (APlayerController* Player = GetController<APlayerController>(); Player && Player->PlayerCameraManager)
		{
			Player->PlayerCameraManager->StartCameraFade(0.f, 1.f, 0.15f, FLinearColor::Black, false, true);
		}
		UGameplayStatics::PlaySound2D(this, FlatlineSound);
	}
}
