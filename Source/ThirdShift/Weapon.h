// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WeaponData.h"
#include "Weapon.generated.h"

class UPointLightComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnAmmoChanged, int32, AmmoInMagazine, int32, ReserveAmmo);

/**
 * A gun. It knows its ammo and how to shoot and reload. The guard decides when that is allowed.
 * The pistol and the shotgun are the same class with different WeaponData.
 */
UCLASS(Blueprintable)
class THIRDSHIFT_API AWeapon : public AActor
{
	GENERATED_BODY()

public:
	AWeapon();

	/** The gun's model. Give the mesh a socket named "Muzzle" at the end of the barrel. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Weapon")
	TObjectPtr<USkeletalMeshComponent> Mesh;

	/** Or a plain model without bones (our own SMG). When it has a mesh, its sockets are used instead of Mesh's. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Weapon")
	TObjectPtr<UStaticMeshComponent> Body;

	/** The model with the sockets (Muzzle, LeftHandGrip, ShellEject): Body if it has a mesh, else Mesh. */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|Weapon")
	USceneComponent* GetModel() const;

	/** The flame at the barrel. Hidden except right after a shot. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Weapon")
	TObjectPtr<UStaticMeshComponent> Flash;

	/** Lights up the room for the same moment. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Weapon")
	TObjectPtr<UPointLightComponent> FlashLight;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon", meta = (ShowOnlyInnerProperties))
	FWeaponData Data;

	/** Seconds a bullet hole stays before it fades away. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon", meta = (ClampMin = "6"))
	float HoleLifeSpan = 90.f;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Weapon")
	int32 AmmoInMagazine = 0;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Weapon")
	int32 ReserveAmmo = 0;

	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Weapon")
	FOnAmmoChanged OnAmmoChanged;

	/** Ammo in the magazine, not reloading, and the last shot is finished. */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|Weapon")
	bool CanFire() const;

	UFUNCTION(BlueprintPure, Category = "ThirdShift|Weapon")
	bool CanReload() const;

	UFUNCTION(BlueprintPure, Category = "ThirdShift|Weapon")
	bool IsReloading() const;

	/** Shoot from Start toward Direction. Returns false if the gun could not fire. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Weapon")
	bool Fire(const FVector& Start, const FVector& Direction);

	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Weapon")
	void StartReload();

	/** Stop reloading. Shells that are already in stay in. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Weapon")
	void CancelReload();

	/** Pick up spare rounds. Returns how many fit. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Weapon")
	int32 AddReserveAmmo(int32 Amount);

	/** Hold the gun in the hand, or put it in its holster. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Weapon")
	void AttachTo(USkeletalMeshComponent* Guard, bool bInHand);

protected:
	virtual void BeginPlay() override;

private:
	void FirePellet(const FVector& Start, const FVector& Direction);
	void LeaveHole(const FHitResult& Hit) const;
	void EjectShell() const;
	void ShowFlash(const FVector& Direction);
	void HideFlash();
	void FinishReloadStep();
	void PlayOnOwner(UAnimMontage* Montage) const;

	/** The game time at which the next shot is possible. */
	double NextShotTime = 0.0;
	FTimerHandle ReloadTimer;
	FTimerHandle FlashTimer;
};
