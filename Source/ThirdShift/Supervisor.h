// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "ShiftEnemy.h"
#include "ShiftEnemyController.h"
#include "Supervisor.generated.h"

class UStaticMeshComponent;

/** What the Supervisor is doing, when he follows the clipboard rules. */
UENUM(BlueprintType)
enum class ESupervisorMood : uint8
{
	Writing,	// Clipboard and pen up. Every click of the pen he steps closer, like Baldi.
	Lowered,	// Clipboard down. You have a few seconds to shoot him in the head.
	Furious,	// He runs at you at full speed.
	Gone		// He gave up at a shut door and is gone behind a wall for a while.
};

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

	// --- The clipboard rules (Oscar, 2026-12-17) ---
	// He holds a clipboard and a pen. Hands up: each click of the pen he steps a bit closer. Shoot him then, and he runs
	// at you at full speed. Shut yourself in the office and he waits at the door, then is gone for a while. Now and then he
	// lowers the clipboard: then you have LoweredTime seconds to shoot him in the head (he is dazed), or he comes running.

	/** Off: he walks and hunts like the other bosses. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Clipboard")
	bool bClipboardRules = false;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Clipboard")
	TObjectPtr<UStaticMeshComponent> Clipboard;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Clipboard")
	TObjectPtr<UStaticMeshComponent> Pen;

	/** Seconds between two clicks at the start. Each click comes a bit sooner, down to MinClickInterval. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Clipboard", meta = (ClampMin = "0.2"))
	float ClickInterval = 1.6f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Clipboard", meta = (ClampMin = "0.2"))
	float MinClickInterval = 0.8f;

	/** How far one step after a click takes him, in cm, and in how many seconds. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Clipboard", meta = (ClampMin = "1"))
	float StepDistance = 90.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Clipboard", meta = (ClampMin = "0.05"))
	float StepTime = 0.35f;

	/** Seconds of writing before he lowers the clipboard: a random number between X and Y. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Clipboard")
	FVector2D WritingTime = FVector2D(16.f, 28.f);

	/** Seconds you have to shoot him in the head while the clipboard is down. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Clipboard", meta = (ClampMin = "0.5"))
	float LoweredTime = 10.f;

	/** His speed when he is furious. The guard walks at 400 and sprints at 600. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Clipboard", meta = (ClampMin = "1"))
	float FuriousSpeed = 540.f;

	/** Seconds he waits at a shut office door before he leaves. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Clipboard", meta = (ClampMin = "0.5"))
	float DoorWaitTime = 10.f;

	/** Seconds he stays away after that. Then he is back where he came from, writing again. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Clipboard", meta = (ClampMin = "0.5"))
	float GoneTime = 25.f;

	/** Loops while his hands are up (played on DefaultSlot). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Clipboard")
	TObjectPtr<UAnimSequenceBase> WritingAnimation;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Clipboard")
	TObjectPtr<USoundBase> PenClickSound;

	/** Heard everywhere the moment he appears (Oscar's bass boom). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Supervisor")
	TObjectPtr<USoundBase> AppearSound;

	/** When he lowers the clipboard: your cue. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Clipboard")
	TObjectPtr<USoundBase> LowerSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Clipboard")
	TObjectPtr<USoundBase> FuriousSound;

	UFUNCTION(BlueprintPure, Category = "ThirdShift|Clipboard")
	ESupervisorMood GetMood() const { return Mood; }

	/** Runs the clipboard rules. Called by his brain every frame. */
	void TickClipboard(float DeltaTime, class AShiftEnemyController* Brain);

	virtual float TakeDamage(float Damage, const FDamageEvent& DamageEvent, AController* EventInstigator, AActor* DamageCauser) override;

protected:
	/** Runs in Blueprint when the stun starts and ends. Use it for an animation or a sound. */
	UFUNCTION(BlueprintImplementableEvent, Category = "ThirdShift|Supervisor", meta = (DisplayName = "On Stun Changed"))
	void ReceiveStunChanged(bool bIsStunned);

	virtual void BeginPlay() override;

private:
	void SetStunned(bool bNewStunned);
	void HandleStunOver();
	void SetMood(ESupervisorMood NewMood);

	bool bStunned = false;
	FTimerHandle StunTimer;

	ESupervisorMood Mood = ESupervisorMood::Writing;
	float MoodLeft = 0.f;		// Seconds until writing or lowered ends, or until he comes back.
	float NextClick = 0.f;
	float CurrentClickInterval = 1.6f;
	float StepLeft = 0.f;
	float WaitAtDoor = 0.f;
	FVector Home = FVector::ZeroVector;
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
