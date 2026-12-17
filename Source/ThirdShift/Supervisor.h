// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "ShiftEnemy.h"
#include "ShiftEnemyController.h"
#include "Supervisor.generated.h"

/**
 * The boss of the blackout. Bullets cannot kill him, only make him kneel for a few seconds.
 * Gunfire does not attract him, but he always has a rough idea where you are.
 */
UCLASS(Blueprintable)
class THIRDSHIFT_API ASupervisor : public AShiftEnemy
{
	GENERATED_BODY()

public:
	ASupervisor();

	/** Damage he takes before he is stunned. A pistol round does 2, and 3 times that to the head. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Supervisor", meta = (ClampMin = "0.1"))
	float StunDamage = 14.f;

	/** Seconds he stands still. Use them to run. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Supervisor", meta = (ClampMin = "0.1"))
	float StunTime = 6.f;

	/** A shot to the head dazes him at once, however much damage it does. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Supervisor")
	bool bHeadshotDazes = true;

	/** Loops while he is dazed: he sways and holds his head. Played on the slot DefaultSlot. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Supervisor")
	TObjectPtr<UAnimSequenceBase> DazeAnimation;

	/** How fast the daze animation plays: slow looks groggy. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Supervisor", meta = (ClampMin = "0.05"))
	float DazeAnimationSpeed = 0.45f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> DazeSound;

	UFUNCTION(BlueprintPure, Category = "ThirdShift|Supervisor")
	bool IsStunned() const { return bStunned; }

	virtual float TakeDamage(float Damage, const FDamageEvent& DamageEvent, AController* EventInstigator, AActor* DamageCauser) override;

protected:
	/** Runs in Blueprint when the stun starts and ends. Use it for an animation or a sound. */
	UFUNCTION(BlueprintImplementableEvent, Category = "ThirdShift|Supervisor", meta = (DisplayName = "On Stun Changed"))
	void ReceiveStunChanged(bool bIsStunned);

private:
	void SetStunned(bool bNewStunned);
	void HandleStunOver();

	bool bStunned = false;
	FTimerHandle StunTimer;
};

/** The Supervisor's brain: a normal enemy brain that also goes looking for the player by itself. */
UCLASS(Blueprintable)
class THIRDSHIFT_API ASupervisorController : public AShiftEnemyController
{
	GENERATED_BODY()

public:
	ASupervisorController();

	/** Every so many seconds he walks to where the player is at that moment. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Supervisor", meta = (ClampMin = "0.5"))
	float HuntInterval = 8.f;

	virtual void Tick(float DeltaTime) override;

private:
	float HuntLeft = 1.f;
};
