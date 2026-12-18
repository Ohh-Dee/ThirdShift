// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GuardCharacter.generated.h"

class ASecurityDesk;
class AWeapon;
class UAnimSequenceBase;
class UAudioComponent;
class UMaterialInstanceDynamic;
class UStaticMeshComponent;
class UBodyPartsComponent;
class UCameraComponent;
class UGuardHUDWidget;
class UInputAction;
class UInputMappingContext;
class USoundBase;
class USpotLightComponent;
class USpringArmComponent;
class UUserWidget;
class UWidgetComponent;
struct FInputActionValue;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnGuardHealthChanged, float, Health, float, MaxHealth);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FOnGuardDied);

/**
 * The player. Walks, sprints (which makes noise), aims over the shoulder, uses things with E,
 * and loses the game by dying. The Blueprint child sets the mesh, animation and input assets.
 */
UCLASS(Blueprintable)
class THIRDSHIFT_API AGuardCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AGuardCharacter();

	// --- Components ---

	/** The stick the camera hangs on. It gets shorter by itself when a wall is in the way. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Camera")
	TObjectPtr<USpringArmComponent> CameraArm;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Camera")
	TObjectPtr<UCameraComponent> Camera;

	/** The ammo counter that floats next to the gun. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|HUD")
	TObjectPtr<UWidgetComponent> AmmoWidget;

	/** Uniform, head or other models that hang on the bones. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Body")
	TObjectPtr<UBodyPartsComponent> BodyParts;

	/** On with F. The lamp hangs on his right shoulder strap and shines where his body faces, and up to
	 *  FlashlightTurnLimit degrees toward where the camera looks. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Flashlight")
	TObjectPtr<USpotLightComponent> Flashlight;

	/** The soft visible cone of light that comes out of the lamp. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Flashlight")
	TObjectPtr<UStaticMeshComponent> FlashlightBeam;

	/** Where the lamp sits on the body, in the mesh's own space and standard pose (cm). make_people.py prints it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Flashlight")
	FVector ChestLampPosition = FVector(-11.4f, 17.8f, 141.9f);

	/** The bone the lamp moves with. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Flashlight")
	FName ChestLampBone = TEXT("spine_05");

	/** The light itself starts this far in front of the lamp, in cm: past his hands and the gun, so they never throw
	 *  a shadow over everything. Close to a wall it comes back. The visible beam still starts at the lamp. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Flashlight", meta = (ClampMin = "0"))
	float FlashlightReach = 75.f;

	/** How far the light may turn away from where his body faces, toward the camera, in degrees. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Flashlight", meta = (ClampMin = "0", ClampMax = "180"))
	float FlashlightTurnLimit = 70.f;

	/** How bright it is on something far away. Close to a wall it dims by itself, or you would only see a white spot. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Flashlight", meta = (ClampMin = "0"))
	float FlashlightBrightness = 120000.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> FlashlightSound;

	// --- Movement ---

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Movement")
	float WalkSpeed = 400.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Movement")
	float SprintSpeed = 650.f;

	/** How fast the body turns toward where he walks, in degrees per second: walking, and at full sprint. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Movement")
	float WalkTurnRate = 220.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Movement")
	float SprintTurnRate = 110.f;

	/** Degrees of lean for each degree per second of turning, at full sprint. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Movement")
	float TurnLean = 0.05f;

	/** Degrees of lean forward or back for each cm/s² of speeding up or braking. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Movement")
	float SpeedLean = 0.006f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Movement")
	float MaxLean = 10.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Movement")
	float AimWalkSpeed = 150.f;

	/** Space: jump. In front of a low wall, a log or a rock he vaults over it or climbs onto it instead. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Input")
	TObjectPtr<UInputAction> JumpAction;

	/** Lowest and highest obstacle he vaults, in cm above his feet. Lower ones he simply steps on. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Movement")
	float VaultMinHeight = 30.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Movement")
	float VaultMaxHeight = 140.f;

	/** How far in front of him an obstacle may be, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Movement")
	float VaultReach = 80.f;

	/** Seconds a vault takes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Movement", meta = (ClampMin = "0.1"))
	float VaultTime = 0.6f;

	/** Played during a vault, on the slot DefaultSlot. Swap it for a real vault animation if you get one. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Movement")
	TObjectPtr<UAnimSequenceBase> VaultAnimation;

	/** Ledges higher than VaultMaxHeight, up to this, he climbs: hands on the edge, pull up, step on. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Movement")
	float ClimbMaxHeight = 220.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Movement", meta = (ClampMin = "0.1"))
	float ClimbTime = 1.1f;

	/** Played while climbing. Empty = the vault animation, slower. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Movement")
	TObjectPtr<UAnimSequenceBase> ClimbAnimation;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> JumpSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> LandSound;

	/** Boots on tiles, concrete or metal. One is picked at random for each step. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TArray<TObjectPtr<USoundBase>> HardSteps;

	/** Boots on snow, soil, grass or forest floor. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TArray<TObjectPtr<USoundBase>> SoftSteps;

	/** If the floor's material name holds one of these words, he walks on soft ground. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TArray<FString> SoftGroundWords = { TEXT("Snow"), TEXT("Ground"), TEXT("Soil"), TEXT("Forest"), TEXT("Mud"), TEXT("Grass"), TEXT("Terrain"), TEXT("Moss") };

	/** Centimetres walked between two steps: at a slow walk and at a full sprint. Speeds between get a stride in between. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	FVector2D StepLength = FVector2D(70.f, 130.f);

	/** Loudness of a step: at a slow walk and at a full sprint. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	FVector2D StepVolume = FVector2D(0.18f, 0.55f);

	/** A short groan when he is hit and lives. One is picked at random. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TArray<TObjectPtr<USoundBase>> HurtSounds;

	/** How far a hit knocks the view, in degrees, and how long that takes in seconds. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Health")
	float HitJolt = 3.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Health", meta = (ClampMin = "0.01"))
	float HitJoltTime = 0.12f;

	/** Seconds the red edge of the screen needs to fade after a hit. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Health", meta = (ClampMin = "0.05"))
	float HurtFlashTime = 0.6f;

	/** True when he stands on snow, soil or the like (see SoftGroundWords): his steps then crunch instead of knock. */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|Sound")
	bool IsOnSoftGround() const;

	/** Panting. It gets louder the longer he sprints, and calms down when he stops. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Sound")
	TObjectPtr<UAudioComponent> Breathing;

	/** Seconds of sprinting until he is fully out of breath. A short sprint only gives a little breathing. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound", meta = (ClampMin = "0.1"))
	float SecondsToOutOfBreath = 9.f;

	/** How fast the breathing gets louder or softer: higher = quicker. Keeps it from jumping in and out. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound", meta = (ClampMin = "0.1"))
	float BreathFadeSpeed = 1.2f;

	/** The heart beat, heard when health is low. Louder and faster the closer he is to death. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Sound")
	TObjectPtr<UAudioComponent> Heartbeat;

	/** Below this part of his health the heart beat starts (0.4 = 40 health of 100). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound", meta = (ClampMin = "0", ClampMax = "1"))
	float HeartbeatBelow = 0.4f;

	/** Seconds to calm down again. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound", meta = (ClampMin = "0.1"))
	float SecondsToCalmDown = 7.f;

	/** 0 = calm, 1 = out of breath. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Sound")
	float OutOfBreath = 0.f;

	/** The breathing volume right now (follows OutOfBreath slowly). */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Sound")
	float BreathVolume = 0.f;

	/** The heart beat volume right now. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Sound")
	float HeartbeatVolume = 0.f;

	// --- Dying ---

	/** Seconds the camera stays in the face of whoever killed him. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Health", meta = (ClampMin = "0"))
	float JumpScareTime = 1.6f;

	/** The long tone of the heart monitor, when the screen goes black. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> FlatlineSound;

	/** Played at full volume when he dies. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> JumpScareSound;

	/** How far away enemies hear sprinting footsteps, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Noise")
	float SprintNoiseRange = 900.f;

	/** Seconds between two footstep noises while sprinting. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Noise", meta = (ClampMin = "0.05"))
	float SprintNoiseInterval = 0.4f;

	// --- Camera ---

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Camera")
	float DefaultArmLength = 100.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Camera")
	float AimArmLength = 75.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Camera")
	float DefaultFOV = 90.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Camera")
	float AimFOV = 70.f;

	/** Use the player's settings (UThirdShiftSettings): keys, look speed, invert, field of view. Runs again when they change. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Settings")
	void ApplySettings();

	/** Seconds to zoom in or out. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Camera", meta = (ClampMin = "0.01"))
	float AimZoomTime = 0.2f;

	/** How far the camera stands to the side, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Camera")
	float ShoulderOffset = 40.f;

	/** How far the camera stands above the guard's middle, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Camera")
	float CameraHeight = 70.f;

	/** The camera slides toward the guard's back when something is closer to it than this, in cm. Doorways are narrow. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Camera", meta = (ClampMin = "0"))
	float CameraMargin = 10.f;

	/** How far the ammo counter hangs beside the muzzle of the gun, in pixels on a 1080p screen. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Camera")
	FVector2D AmmoCounterOffset = FVector2D(35.f, -15.f);

	/** Seconds to move from one shoulder to the other. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Camera", meta = (ClampMin = "0.01"))
	float ShoulderSwitchTime = 0.5f;

	// --- Interacting ---

	/** How far from the guard things can be used, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Interact")
	float InteractDistance = 220.f;

	/** The thickness of the line that looks for things to use. Thicker is more forgiving. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Interact")
	float InteractRadius = 15.f;

	// --- Health ---

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Health", meta = (ClampMin = "1"))
	float MaxHealth = 100.f;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Health")
	float Health = 100.f;

	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Health")
	FOnGuardHealthChanged OnHealthChanged;

	/** Gives health back, up to MaxHealth. Returns how much was healed (0 when already full or dead). */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Health")
	float Heal(float Amount);

	/** Fires once. The game mode listens to this: dying is the only way to lose. */
	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Health")
	FOnGuardDied OnDied;

	// --- Weapons ---

	/** The guns the guard carries: key 1 takes the first, key 2 the second. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Weapons")
	TArray<TSubclassOf<AWeapon>> WeaponClasses;

	/** How many guns he can carry: keys 1, 2 and 3. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapons")
	int32 MaxWeapons = 3;

	/** Seconds without aiming before the guard puts the gun away. Aiming takes it out again. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapons")
	float HolsterDelay = 30.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|HUD")
	TSubclassOf<UGuardHUDWidget> HUDClass;

	/** Shown in the middle of the screen while aiming. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|HUD")
	TSubclassOf<UUserWidget> ReticleClass;

	// --- Input (set in the Blueprint child) ---

	/** Every key layout that is active while playing. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Input")
	TArray<TObjectPtr<UInputMappingContext>> MappingContexts;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Input")
	TObjectPtr<UInputAction> MoveAction;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Input")
	TObjectPtr<UInputAction> LookAction;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Input")
	TObjectPtr<UInputAction> SprintAction;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Input")
	TObjectPtr<UInputAction> AimAction;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Input")
	TObjectPtr<UInputAction> InteractAction;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Input")
	TObjectPtr<UInputAction> FireAction;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Input")
	TObjectPtr<UInputAction> ReloadAction;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Input")
	TObjectPtr<UInputAction> SwitchShoulderAction;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Input")
	TObjectPtr<UInputAction> FlashlightAction;

	/** One action per weapon, in the same order as WeaponClasses. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Input")
	TArray<TObjectPtr<UInputAction>> WeaponActions;

	// --- State, also read by the Animation Blueprint through UGuardAnimInstance ---

	UFUNCTION(BlueprintPure, Category = "ThirdShift|State")
	bool IsAiming() const { return bIsAiming; }

	/** True only when really running: Shift is held, the guard moves and does not aim. */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|State")
	bool IsSprinting() const;

	UFUNCTION(BlueprintPure, Category = "ThirdShift|State")
	bool IsAtDesk() const;

	UFUNCTION(BlueprintPure, Category = "ThirdShift|State")
	bool IsDead() const { return bIsDead; }

	/** 1 just after a hit, fading to 0: how strongly the HUD shows red at the screen's edges. */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|State")
	float GetHurtFlash() const { return HurtFlash; }

	UFUNCTION(BlueprintPure, Category = "ThirdShift|State")
	AWeapon* GetEquippedWeapon() const;

	UFUNCTION(BlueprintPure, Category = "ThirdShift|State")
	bool IsHolstered() const { return bHolstered; }

	/** 0 = first weapon, 1 = second, -1 = none. */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|State")
	int32 GetEquippedIndex() const { return EquippedIndex; }

	UFUNCTION(BlueprintPure, Category = "ThirdShift|State")
	bool IsOverLeftShoulder() const { return bLeftShoulder; }

	/** Aiming, not at the desk, and the gun itself is ready. */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|State")
	bool CanFire() const;

	// --- Actions. The keys call these, and so can Blueprint. ---

	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Actions")
	void SetAiming(bool bNewAiming);

	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Actions")
	void SetSprinting(bool bNewSprinting);

	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Actions")
	void StartInteract();

	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Actions")
	void StopInteract();

	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Actions")
	void Fire();

	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Actions")
	void Reload();

	/** Take out weapon 0, 1, ... from WeaponClasses. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Actions")
	void EquipWeapon(int32 Index);

	/** Pick up a gun into a free slot and take it in hand. A gun he already has gives its ammo instead. False when full. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Weapons")
	bool GiveWeapon(TSubclassOf<AWeapon> WeaponClass);

	/** Hand over the gun in his hand (to the weapon wall). Returns its class, or nothing if it is his last gun or reloading. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Weapons")
	TSubclassOf<AWeapon> TakeEquippedWeapon();

	UFUNCTION(BlueprintPure, Category = "ThirdShift|Weapons")
	bool HasWeapon(TSubclassOf<AWeapon> WeaponClass) const;

	UFUNCTION(BlueprintPure, Category = "ThirdShift|Weapons")
	int32 CountWeapons() const;

	UFUNCTION(BlueprintPure, Category = "ThirdShift|Weapons")
	bool HasFreeSlot() const;

	/** Look over the other shoulder. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Actions")
	void SwitchShoulder();

	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Actions")
	void ToggleFlashlight();

	UFUNCTION(BlueprintPure, Category = "ThirdShift|Actions")
	bool IsFlashlightOn() const;

	/** Jump, or vault over what stands in front of him. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Actions")
	void JumpOrVault();

	/** Vault if there is something to vault over. Returns false when there is not. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Actions")
	bool TryVault();

	UFUNCTION(BlueprintPure, Category = "ThirdShift|State")
	bool IsVaulting() const { return VaultLeft > 0.f; }

	UFUNCTION(BlueprintPure, Category = "ThirdShift|State")
	bool IsClimbing() const { return VaultLeft > 0.f && bClimbing; }

	/** Where his hands grab the edge during a vault or a climb (world space), and how much they should reach for it (0 to 1).
	 *  UGuardAnimInstance passes these on to the Animation Blueprint for hand IK. */
	FVector GetLedgeHand(bool bLeft) const;
	float GetLedgeHandAlpha() const;

	/** Seconds the close-up of his killer takes, or 0 when there is none. The end screen waits for it. */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|Health")
	float GetJumpScareLength() const;

	/** True from the end of the jump scare on: the screen is black and the heart monitor shows a flat line. */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|Health")
	bool IsPastJumpScare() const { return bIsDead && (ScareTime < 0.f || ScareTime >= JumpScareTime); }
	void UpdateFlashlight(float DeltaTime);

	/** Show a text at the bottom of the screen, such as a note. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|HUD")
	void ShowMessage(const FText& NewMessage, float Seconds);

	/** The text to show right now, or an empty one. */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|HUD")
	FText GetMessageText() const;

	/** Fill the spare ammo of every gun. Returns false when all of it was full already. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Actions")
	bool RefillReserveAmmo();

	/** Whether any gun has room for spare ammo. */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|Actions")
	bool NeedsAmmo() const;

	/** What E would use right now, or nothing. The HUD uses this to show a hint. */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|Actions")
	AActor* FindInteractable() const;

	virtual float TakeDamage(float Damage, const FDamageEvent& DamageEvent, AController* EventInstigator, AActor* DamageCauser) override;
	virtual void Tick(float DeltaTime) override;

protected:
	virtual void BeginPlay() override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
	virtual void PawnClientRestart() override;
	virtual void Landed(const FHitResult& Hit) override;

	/** The mapping contexts in use right now: the originals, or copies with the player's own keys. */
	UPROPERTY(Transient)
	TArray<TObjectPtr<const UInputMappingContext>> ActiveContexts;

	float LookSensitivity = 1.f;
	bool bInvertLook = false;

	/** Runs in Blueprint when the guard dies. Use it for sounds or a death animation. */
	UFUNCTION(BlueprintImplementableEvent, Category = "ThirdShift|Health", meta = (DisplayName = "On Died"))
	void ReceiveDied();

private:
	void Move(const FInputActionValue& Value);
	void Look(const FInputActionValue& Value);
	void StartAim() { SetAiming(true); }
	void StopAim() { SetAiming(false); }
	void StartSprint() { SetSprinting(true); }
	void StopSprint() { SetSprinting(false); }
	void UpdateMoveSpeed();
	void UpdateSprintNoise(float DeltaTime);

	/** Plays a footstep each time he has walked one stride on the ground. */
	void UpdateFootsteps(float DeltaTime);

	/** Fades the red edge and turns the view a bit after a hit. */
	void UpdateHurt(float DeltaTime);
	void UpdateCamera(float DeltaTime);
	void UpdateAmmoWidget();
	void UpdateVault(float DeltaTime);
	void UpdateBreathing(float DeltaTime);
	void UpdateHeartbeat(float DeltaTime);
	void UpdateLean(float DeltaTime);

	FQuat BaseMeshRotation = FQuat::Identity;
	FRotator Lean = FRotator::ZeroRotator;
	float LastYaw = 0.f;
	FVector LastVelocity = FVector::ZeroVector;
	void UpdateJumpScare(float DeltaTime);
	FVector GetChestLampLocation() const;
	void SetLampGlow(bool bOn);

	float VaultLeft = 0.f;
	FVector VaultStart = FVector::ZeroVector;
	FVector VaultEnd = FVector::ZeroVector;
	float VaultTop = 0.f;           // Height of his middle at the top of the arc.
	float VaultDuration = 0.6f;     // VaultTime or ClimbTime.
	bool bClimbing = false;
	FVector LedgeEdge = FVector::ZeroVector;	// The middle of the edge his hands grab.
	FVector LedgeSide = FVector::RightVector;
	FVector LampFromBone = FVector::ZeroVector;
	FRotator LightRotation = FRotator::ZeroRotator;
	float ScareTime = -1.f;         // Seconds since the scare started, or below 0 when there is none.
	TWeakObjectPtr<AActor> LastAttacker;
	TWeakObjectPtr<AActor> Killer;
	FVector ScareFrom = FVector::ZeroVector;

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> LampLens;

	/** The largest shoulder offset that fits between the walls here. Side: 1 = right, -1 = left. */
	float FindShoulderRoom(float Side, float ArmLength) const;

	float ShoulderRoom = 0.f;
	void AttachWeapons();
	void SpawnWeapons();
	void SetHolstered(bool bNewHolstered);
	void Die();

	bool bIsAiming = false;
	bool bWantsToSprint = false;
	bool bIsDead = false;
	bool bHolstered = true;
	float SecondsSinceAiming = 0.f;
	float NextNoiseIn = 0.f;

	float HurtFlash = 0.f;
	FRotator JoltLeft = FRotator::ZeroRotator; // The part of the hit's jolt still to come.

	/** Centimetres walked since the last footstep. */
	float StepDistance = 0.f;
	float AimAlpha = 0.f;       // 0 = normal camera, 1 = fully zoomed in.
	bool bLeftShoulder = false;
	FText Message;
	double MessageEnd = 0.0;
	float ShoulderAlpha = 0.f;  // 0 = right shoulder, 1 = left.

	UPROPERTY()
	TArray<TObjectPtr<AWeapon>> Weapons;
	int32 EquippedIndex = INDEX_NONE;
	bool bFireHeld = false;

	UPROPERTY()
	TObjectPtr<UGuardHUDWidget> GuardHUD;

	UPROPERTY()
	TObjectPtr<UUserWidget> Reticle;

	/** The thing E is being held on, so it can be told when E is released. */
	TWeakObjectPtr<AActor> CurrentInteractable;
	TWeakObjectPtr<ASecurityDesk> CurrentDesk;
};
