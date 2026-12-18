// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/SaveGame.h"
#include "SecurityInteractable.h"
#include "WeaponWall.generated.h"

class AWeapon;
class AGuardCharacter;
class USoundBase;
class UStaticMeshComponent;

/** What hangs on the weapon wall. Saved in Saved/SaveGames/Armory.sav, so it is still there the next night. */
UCLASS()
class THIRDSHIFT_API UArmorySave : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY()
	TArray<FSoftClassPath> Weapons;
};

/**
 * A rack in the security office (9.11). Press E to hang the gun in your hand on it, or to take one from it.
 * Guns on the wall stay there for the next nights, also after dying; guns you only carry are lost when the night ends.
 */
UCLASS(Blueprintable)
class THIRDSHIFT_API AWeaponWall : public AActor, public ISecurityInteractable
{
	GENERATED_BODY()

public:
	AWeaponWall();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Wall")
	TObjectPtr<UStaticMeshComponent> Rack;

	/** Where the guns hang, seen from the rack. As many places as guns fit. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Wall")
	TArray<FTransform> Hooks;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Wall")
	float UseDistance = 220.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> HangSound;

	/** The guns on the wall now. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Wall")
	TArray<TSubclassOf<AWeapon>> Stored;

	/** Take from the wall first (a gun he does not have, if he has room), else hang up the gun in his hand. */
	virtual void Interact_Implementation(AActor* Interactor) override;
	virtual void StopInteract_Implementation(AActor* Interactor) override {}
	virtual bool CanInteract_Implementation(const AActor* Interactor) const override;

	/** Hang the guns in Stored on their hooks again. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Wall")
	void RefreshGuns() { ShowGuns(); }

	/** Forget every gun on the wall (a new save). */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Wall")
	static void ClearSaved();

	static const FString SlotName;

protected:
	virtual void BeginPlay() override;

private:
	int32 FindTakeable(const AGuardCharacter* Guard) const;
	bool CanHang(const AGuardCharacter* Guard) const;
	void Save() const;
	void ShowGuns();

	UPROPERTY()
	TArray<TObjectPtr<USceneComponent>> Shown;
};

/** A gun lying somewhere. E picks it up (the SMG in the server room). */
UCLASS(Blueprintable)
class THIRDSHIFT_API AWeaponPickup : public AActor, public ISecurityInteractable
{
	GENERATED_BODY()

public:
	AWeaponPickup();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Pickup")
	TObjectPtr<UStaticMeshComponent> Model;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Pickup")
	TSubclassOf<AWeapon> WeaponClass;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Pickup")
	float UseDistance = 200.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> PickupSound;

	virtual void Interact_Implementation(AActor* Interactor) override;
	virtual void StopInteract_Implementation(AActor* Interactor) override {}
	virtual bool CanInteract_Implementation(const AActor* Interactor) const override;
};
