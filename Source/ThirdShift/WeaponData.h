// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "WeaponData.generated.h"

class UAnimMontage;
class UNiagaraSystem;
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
	float Range = 6000.f;

	/** How far away enemies hear a shot, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon", meta = (ClampMin = "0"))
	float NoiseRange = 3500.f;

	// --- Looks and sounds. All of these may stay empty. ---

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	TObjectPtr<USoundBase> FireSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	TObjectPtr<UNiagaraSystem> MuzzleFlash;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	TObjectPtr<UNiagaraSystem> ImpactEffect;

	/** Played on the guard. Needs a matching Slot in the Animation Blueprint. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	TObjectPtr<UAnimMontage> FireMontage;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Weapon")
	TObjectPtr<UAnimMontage> ReloadMontage;
};
