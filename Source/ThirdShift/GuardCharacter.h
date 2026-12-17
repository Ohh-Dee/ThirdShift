// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GuardCharacter.generated.h"

class ASecurityDesk;
class AWeapon;
class UCameraComponent;
class UGuardHUDWidget;
class UInputAction;
class UInputMappingContext;
class USpringArmComponent;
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

	/** Higher = the camera moves to the shoulder faster. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Camera")
	float AimZoomSpeed = 10.f;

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

	/** The spot on the skeleton that holds the gun. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Weapons")
	FName WeaponSocket = TEXT("HandGrip_R");

	/** Turns the gun in the hand. Our guns point along +X, but Manny's hand socket expects +Y, so turn them 90 degrees. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	FRotator WeaponRotation = FRotator(0.f, 90.f, 0.f);

	/** Seconds without aiming before the guard puts the gun away. Aiming takes it out again. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapons")
	float HolsterDelay = 30.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|HUD")
	TSubclassOf<UGuardHUDWidget> HUDClass;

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
	void SpawnWeapons();
	void SetHolstered(bool bNewHolstered);
	void Die();

	bool bIsAiming = false;
	bool bWantsToSprint = false;
	bool bIsDead = false;
	bool bHolstered = true;
	float SecondsSinceAiming = 0.f;
	float NextNoiseIn = 0.f;

	UPROPERTY()
	TArray<TObjectPtr<AWeapon>> Weapons;
	int32 EquippedIndex = INDEX_NONE;

	UPROPERTY()
	TObjectPtr<UGuardHUDWidget> GuardHUD;

	/** The thing E is being held on, so it can be told when E is released. */
	TWeakObjectPtr<AActor> CurrentInteractable;
	TWeakObjectPtr<ASecurityDesk> CurrentDesk;
};
