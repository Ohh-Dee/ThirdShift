// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "ShiftEnemy.generated.h"

class UAnimSequenceBase;
class UBodyPartsComponent;
class USkeletalMesh;
class USoundBase;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnEnemyDied, AShiftEnemy*, Enemy);

/**
 * The body of an enemy: health, headshots, attacking and dying.
 * The thinking (wander, listen, chase) is in AShiftEnemyController.
 */
UCLASS(Blueprintable)
class THIRDSHIFT_API AShiftEnemy : public ACharacter
{
	GENERATED_BODY()

public:
	AShiftEnemy();

	/** Uniform, head or other models that hang on the bones. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Body")
	TObjectPtr<UBodyPartsComponent> BodyParts;

	/** Every new enemy gets the next body of this list, so no two in a row look the same. Empty = always the body of the Mesh component. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Body")
	TArray<TObjectPtr<USkeletalMesh>> Bodies;

	// --- Movement ---

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Movement")
	float WalkSpeed = 75.f;

	/** Speed while chasing the player. The same as walking by default: slow, but it never stops. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Movement")
	float ChaseSpeed = 75.f;

	// --- Health ---

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Health", meta = (ClampMin = "0.1"))
	float MaxHealth = 6.f;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Health")
	float Health = 6.f;

	/** Hits on these bones count as headshots. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Health")
	TArray<FName> HeadBones = { TEXT("head"), TEXT("neck_01"), TEXT("neck_02") };

	/** Damage is multiplied by this for a headshot. The default kills at once. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Health", meta = (ClampMin = "1"))
	float HeadshotMultiplier = 100.f;

	/** Seconds until the body disappears. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Health")
	float CorpseTime = 20.f;

	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Health")
	FOnEnemyDied OnDied;

	// --- Attack ---

	/** How close the player must be, in cm, measured between the middles of both bodies. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Attack")
	float AttackRange = 130.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Attack")
	float AttackDamage = 20.f;

	/** Seconds between the start of a swing and the hit. The player can step away in this time. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Attack", meta = (ClampMin = "0.01"))
	float AttackWindup = 0.5f;

	/** Seconds from one attack to the next. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Attack", meta = (ClampMin = "0.1"))
	float AttackInterval = 1.6f;

	/** One of these plays at random. The Animation Blueprint needs a Slot named DefaultSlot. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Attack")
	TArray<TObjectPtr<UAnimSequenceBase>> AttackAnimations;

	// --- Sounds. One of each list plays at random; empty lists stay quiet. ---

	/** Moans now and then while it walks around. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TArray<TObjectPtr<USoundBase>> IdleSounds;

	/** Seconds between two moans, at least and at most. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	FVector2D IdleSoundInterval = FVector2D(4.f, 11.f);

	/** When it starts to chase the player. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TArray<TObjectPtr<USoundBase>> AlertSounds;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TArray<TObjectPtr<USoundBase>> AttackSounds;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TArray<TObjectPtr<USoundBase>> HurtSounds;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TArray<TObjectPtr<USoundBase>> DeathSounds;

	/** Lower = a bigger, deeper voice. Every enemy also gets a little random change, so a crowd does not sound like one. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound", meta = (ClampMin = "0.1"))
	float VoicePitch = 1.f;

	/** Play one sound of the list from its head. */
	void Say(const TArray<TObjectPtr<USoundBase>>& Sounds);

	// --- Functions ---

	UFUNCTION(BlueprintPure, Category = "ThirdShift|Health")
	bool IsDead() const { return bIsDead; }

	UFUNCTION(BlueprintPure, Category = "ThirdShift|Attack")
	bool IsInAttackRange(const AActor* Target) const;

	/** Swing at the target. Does nothing when too soon after the last attack. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Attack")
	bool TryAttack(AActor* Target);

	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Movement")
	virtual void SetChasing(bool bNewChasing);

	/** Walk this many times faster, with the steps of the animation to match. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Movement")
	void Hurry(float Factor);

	virtual float TakeDamage(float Damage, const FDamageEvent& DamageEvent, AController* EventInstigator, AActor* DamageCauser) override;

protected:
	virtual void BeginPlay() override;

	virtual void Die();

	/** Stop a swing that has not landed yet. */
	void CancelAttack();

	/** Runs in Blueprint when the enemy dies. */
	UFUNCTION(BlueprintImplementableEvent, Category = "ThirdShift|Health", meta = (DisplayName = "On Died"))
	void ReceiveDied();

private:
	void LandAttack();
	void Moan();
	FTimerHandle MoanTimer;
	bool bChasing = false;
	float OwnPitch = 1.f;

	bool bIsDead = false;
	double NextAttackTime = 0.0;
	TWeakObjectPtr<AActor> AttackTarget;
	FTimerHandle AttackTimer;
};
