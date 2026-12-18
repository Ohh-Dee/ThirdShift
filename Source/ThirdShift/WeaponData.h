// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "Templates/SubclassOf.h"
#include "WeaponData.generated.h"

class UAnimMontage;
class UAnimationAsset;
class UNiagaraSystem;
class UMaterialInterface;
class USoundBase;

/** All the numbers that make one gun different from another. */
USTRUCT(BlueprintType)
struct THIRDSHIFT_API FWeaponData
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	FText WeaponName;

	// --- Ammo ---

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon", meta = (ClampMin = "1"))
	int32 MagazineSize = 7;

	/** Spare rounds at the start of the night. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon", meta = (ClampMin = "0"))
	int32 StartReserve = 28;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon", meta = (ClampMin = "0"))
	int32 MaxReserve = 42;

	/** Seconds for a full reload, or for one shell when loading one at a time. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon", meta = (ClampMin = "0.05"))
	float ReloadTime = 2.f;

	/** True for a shotgun that takes one shell after another. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	bool bLoadsOneAtATime = false;

	// --- Shooting ---

	/** Bullets per shot. A shotgun fires several at once. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon", meta = (ClampMin = "1"))
	int32 PelletCount = 1;

	/** How far pellets can stray from the middle, in degrees. 0 = perfectly straight. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon", meta = (ClampMin = "0"))
	float SpreadDegrees = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon", meta = (ClampMin = "0"))
	float DamagePerPellet = 2.f;

	/** Seconds before the next shot is possible. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon", meta = (ClampMin = "0.01"))
	float FireDelay = 0.15f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon", meta = (ClampMin = "1"))
	float Range = 5000.f;

	/** The thickness of a bullet, in cm. Thicker is more forgiving. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon", meta = (ClampMin = "0"))
	float BulletRadius = 12.f;

	/** A shot that passes the head this closely still counts as a headshot, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon", meta = (ClampMin = "0"))
	float HeadshotRadius = 15.f;

	/** How far away enemies hear a shot, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon", meta = (ClampMin = "0"))
	float NoiseRange = 3500.f;

	// --- Where it sits on the guard's skeleton ---

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	FName HandSocket = TEXT("PistolSocket");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	FName HolsterSocket = TEXT("HolsterSocket");

	/** Moves the gun from its holster socket, so two guns can share one (the SMG hangs next to the shotgun). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	FTransform HolsterOffset = FTransform::Identity;

	/** Not drawn while it is not in hand. Oscar (2026-12-18): the SMG on the back went through the floor, so it is just
	 *  carried out of sight. The gun is still there: its bullets, its slot and the keys work the same. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	bool bHiddenWhenHolstered = false;

	/** How the arms hold it: 0 = like the pistol, 1 = with both hands, like the shotgun. Read by UGuardAnimInstance. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	int32 PoseIndex = 0;

	/** True: keeps firing while the button is held (the SMG). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	bool bAutomatic = false;

	// --- Looks and sounds. All of these may stay empty. ---

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	TObjectPtr<USoundBase> FireSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	TObjectPtr<UNiagaraSystem> MuzzleFlash;

	/** Flame models that point along +X. One of them shows for a moment with each shot, turned at random. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	TArray<TObjectPtr<UStaticMesh>> FlashMeshes;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	float FlashSize = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	TObjectPtr<UNiagaraSystem> ImpactEffect;

	/** Bullet holes left on walls and things (decal materials). One is picked at random for each hit. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	TArray<TObjectPtr<UMaterialInterface>> HoleDecals;

	/** How wide a hole is, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	float HoleSize = 6.f;

	/** The gun's own movement when it fires, such as the slide or the pump. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	TObjectPtr<UAnimationAsset> GunFireAnimation;

	/** The empty case that flies out, from the gun's "ShellEject" socket. Empty = none. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	TSubclassOf<AActor> ShellClass;

	/** Speed of the empty case: X = to the guard's right, Y = up. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	FVector2D ShellSpeed = FVector2D(220.f, 180.f);

	/** Played on the guard. Needs a matching Slot in the Animation Blueprint. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	TObjectPtr<UAnimMontage> FireMontage;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	TObjectPtr<UAnimMontage> ReloadMontage;
};
