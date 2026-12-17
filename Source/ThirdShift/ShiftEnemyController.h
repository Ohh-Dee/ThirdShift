// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "AIController.h"
#include "Perception/AIPerceptionTypes.h"
#include "ShiftEnemyController.generated.h"

class UAIPerceptionComponent;
class UAISenseConfig_Hearing;
class UAISenseConfig_Sight;

UENUM(BlueprintType)
enum class EEnemyState : uint8
{
	/** Stand around and stroll near the place where it appeared. */
	Wander,
	/** Walk to a noise, or to where the player was last seen. */
	Investigate,
	/** The player is in sight. Walk to them and attack. */
	Chase
};

/**
 * The brain of an enemy. It is always in exactly one state, and what it sees and hears moves it
 * from one state to the next.
 */
UCLASS(Blueprintable)
class THIRDSHIFT_API AShiftEnemyController : public AAIController
{
	GENERATED_BODY()

public:
	AShiftEnemyController();

	// --- Senses ---

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Senses")
	float SightRadius = 1200.f;

	/** It keeps seeing the player up to this distance. Larger than SightRadius, so sight does not flicker. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Senses")
	float LoseSightRadius = 1500.f;

	/** Degrees it can see to each side. 60 = a cone of 120 degrees. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Senses")
	float SightHalfAngle = 60.f;

	/** The farthest it can hear anything. Each noise also has a range of its own. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Senses")
	float HearingRange = 5000.f;

	/** Noises this enemy does not react to. The Supervisor gets "Gunfire" here. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Senses")
	TArray<FName> IgnoredNoises;

	// --- Behavior ---

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Behavior")
	float WanderRadius = 800.f;

	/** Shortest and longest pause between two strolls, in seconds. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Behavior")
	float IdleTimeMin = 2.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Behavior")
	float IdleTimeMax = 6.f;

	/** Seconds it stays at a noise before it gives up. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Behavior")
	float SearchTime = 4.f;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Behavior")
	EEnemyState State = EEnemyState::Wander;

	/** Walk to a place and look around there. Ignored while chasing, because seeing beats hearing. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Behavior")
	void Investigate(const FVector& Location);

	/** Stop hunting and walk back to where it came from. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Behavior")
	void Forget();

	virtual void Tick(float DeltaTime) override;

protected:
	virtual void OnPossess(APawn* InPawn) override;
	virtual void OnMoveCompleted(FAIRequestID RequestID, const FPathFollowingResult& Result) override;

	/** Every frame while it sees the player. */
	virtual void TickChase(float DeltaTime);

	TWeakObjectPtr<AActor> Target;

	void StartChase(AActor* NewTarget);

private:
	UFUNCTION()
	void HandlePerception(AActor* Actor, FAIStimulus Stimulus);

	void StartWander();
	void StrollSomewhere();

	UPROPERTY(VisibleAnywhere, Category = "ThirdShift|Senses")
	TObjectPtr<UAIPerceptionComponent> Senses;

	UPROPERTY()
	TObjectPtr<UAISenseConfig_Sight> Sight;

	UPROPERTY()
	TObjectPtr<UAISenseConfig_Hearing> Hearing;

	FVector Home = FVector::ZeroVector;

	/** Seconds left of standing still. */
	float WaitLeft = 0.f;
};
