// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GuardCharacter.generated.h"

class ASecurityDesk;
class AWeapon;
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

	/** On with F. Shines where the camera looks. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Flashlight")
	TObjectPtr<USpotLightComponent> Flashlight;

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

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Movement")
	float AimWalkSpeed = 150.f;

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

	/** Fires once. The game mode listens to this: dying is the only way to lose. */
	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Health")
	FOnGuardDied OnDied;

	// --- Weapons ---

	/** The guns the guard carries: key 1 takes the first, key 2 the second. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Weapons")
	TArray<TSubclassOf<AWeapon>> WeaponClasses;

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

	/** Look over the other shoulder. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Actions")
	void SwitchShoulder();

	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Actions")
	void ToggleFlashlight();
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
	void UpdateCamera(float DeltaTime);
	void UpdateAmmoWidget();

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
	float AimAlpha = 0.f;       // 0 = normal camera, 1 = fully zoomed in.
	bool bLeftShoulder = false;
	FText Message;
	double MessageEnd = 0.0;
	float ShoulderAlpha = 0.f;  // 0 = right shoulder, 1 = left.

	UPROPERTY()
	TArray<TObjectPtr<AWeapon>> Weapons;
	int32 EquippedIndex = INDEX_NONE;

	UPROPERTY()
	TObjectPtr<UGuardHUDWidget> GuardHUD;

	UPROPERTY()
	TObjectPtr<UUserWidget> Reticle;

	/** The thing E is being held on, so it can be told when E is released. */
	TWeakObjectPtr<AActor> CurrentInteractable;
	TWeakObjectPtr<ASecurityDesk> CurrentDesk;
};
