// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Math/RandomStream.h"
#include "ShiftManager.generated.h"

class AEnemySpawner;
class ARepairPanel;
class ASupervisor;
class UShiftHUDWidget;
class USoundBase;
class USuspicionComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnPowerChanged, float, Power, float, MaxPower);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnClockChanged, FText, ClockText);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FOnPowerOut);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FOnShiftWon);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FOnSupervisorSpawn);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnPanelBroken, ARepairPanel*, Panel);

/**
 * Runs the night: power, the clock, the seed and when panels break. Place exactly one per level.
 *
 * It announces what happens through the events below. The HUD, lights and enemies listen to those,
 * so this class does not need to know about them.
 */
UCLASS(Blueprintable)
class THIRDSHIFT_API AShiftManager : public AActor
{
	GENERATED_BODY()

public:
	AShiftManager();

	/** Find the shift manager of this level. Returns nothing if the level has none. */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|Shift", meta = (WorldContext = "WorldContextObject"))
	static AShiftManager* GetShiftManager(const UObject* WorldContextObject);

	// --- Power ---

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Power", meta = (ClampMin = "1"))
	float MaxPower = 100.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Power")
	float Power = 100.f;

	/** Power lost per second, always. Very little: the power only runs out when breakers stay broken or doors stay shut. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Power", meta = (ClampMin = "0"))
	float BaseDrain = 0.02f;

	/** Extra power lost per second while someone watches the cameras. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Power", meta = (ClampMin = "0"))
	float CameraDrain = 0.05f;

	/** Extra power lost per second for each broken panel. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Power", meta = (ClampMin = "0"))
	float BrokenPanelDrain = 0.35f;

	/** Extra power lost per second for each closed safe door. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Power", meta = (ClampMin = "0"))
	float DoorDrain = 0.2f;

	/** The security desk sets this while the player watches the cameras. */
	UPROPERTY(BlueprintReadWrite, Category = "ThirdShift|Power")
	bool bCamerasInUse = false;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Power")
	bool bPowerOut = false;

	/** Every actor with this tag goes dark when the power runs out. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Power")
	FName BlackoutTag = TEXT("ShiftLight");

	/** Seconds of darkness before the Supervisor comes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Power", meta = (ClampMin = "0.1"))
	float SupervisorDelay = 20.f;

	/** Who comes in a blackout. Appears at the enemy spawner farthest from the player. Empty = nobody. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Power")
	TSubclassOf<ASupervisor> SupervisorClass;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Power")
	TObjectPtr<ASupervisor> Supervisor;

	/** The suspicion meter and the demi-boss. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ThirdShift|Suspicion")
	TObjectPtr<USuspicionComponent> Suspicion;

	// --- Clock ---

	/** Real seconds from 12 AM to 6 AM. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Shift", meta = (ClampMin = "1"))
	float ShiftLengthSeconds = 480.f;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Shift")
	float ElapsedTime = 0.f;

	/** True once the night has ended, by winning or by losing. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Shift")
	bool bShiftOver = false;

	// --- Nights (9.12) ---

	/** Which night this is, 1 to 7. The menu passes it along as "Night=3"; without it, night 1. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Night")
	int32 Night = 1;

	/** Each night after the first: breakers break this much sooner, and monsters come this much sooner (0.08 = 8 %). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Night")
	float HarderPerNight = 0.08f;

	/** Each night after the first, power drains this much faster. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Night")
	float DrainPerNight = 0.06f;

	/** Make this night as hard as its number says. Called by BeginPlay; the numbers in the level are night 1's. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Night")
	void ApplyNight(int32 NewNight);

	// --- Seed ---

	/** 0 = a new random night each time. Any other number replays that exact night. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Shift")
	int32 Seed = 0;

	/** The seed this night really uses. Show this one to the player. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Shift")
	int32 ActiveSeed = 0;

	// --- Panels ---

	/** Panels that can break. Leave empty to use every panel in the level. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "ThirdShift|Panel")
	TArray<TObjectPtr<ARepairPanel>> RepairPanels;

	/** Shortest and longest wait, in seconds, before the next panel breaks. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Panel", meta = (ClampMin = "0.1"))
	float BreakIntervalMin = 40.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Panel", meta = (ClampMin = "0.1"))
	float BreakIntervalMax = 70.f;

	/** How often the breaker of the moving room (the one with a Shift Room To Trigger) breaks at least in one night.
	 *  Spread over the night, so the room changes several times in every run. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Panel", meta = (ClampMin = "0"))
	int32 MinRoomPanelBreaks = 3;
	/** Other times, that breaker is this many times as likely to break as any other one. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Panel", meta = (ClampMin = "0"))
	float RoomPanelWeight = 3.f;
	/** How often the moving room's breaker broke this night. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Panel")
	int32 RoomPanelBreaks = 0;
	// --- Sound ---

	/** The machines stop. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> PowerOutSound;

	/** The clock strikes six. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> WinSound;

	// --- HUD ---

	/** The widget with the power bar and clock. Use WBP_ShiftHUD here, or leave the plain built-in one. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|HUD")
	TSubclassOf<UShiftHUDWidget> HUDClass;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|HUD")
	TObjectPtr<UShiftHUDWidget> ShiftHUD;

	// --- Events ---

	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Power")
	FOnPowerChanged OnPowerChanged;

	/** Fires once, when the power reaches zero. */
	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Power")
	FOnPowerOut OnPowerOut;

	/** Fires once, some time after the power went out. The Supervisor is in the level by then. */
	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Power")
	FOnSupervisorSpawn OnSupervisorSpawn;

	/** Fires when the hour on the clock changes. */
	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Shift")
	FOnClockChanged OnClockChanged;

	/** Fires once, at 6 AM. */
	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Shift")
	FOnShiftWon OnShiftWon;

	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Panel")
	FOnPanelBroken OnPanelBroken;

	// --- Functions ---

	/** Power lost per second right now. */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|Power")
	float GetDrainRate() const;

	/** The time as the HUD shows it: "12 AM", "1 AM" ... "6 AM". */
	UFUNCTION(BlueprintPure, Category = "ThirdShift|Shift")
	FText GetClockText() const;

	UFUNCTION(BlueprintPure, Category = "ThirdShift|Panel")
	int32 GetBrokenPanelCount() const;

	UFUNCTION(BlueprintPure, Category = "ThirdShift|Power")
	int32 GetClosedDoorCount() const;

	/** Make a boss appear at the enemy spawner farthest from the player. Returns nothing if there is no spawner. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Shift")
	ASupervisor* SpawnBoss(TSubclassOf<ASupervisor> BossClass);

	/** Make a boss appear at exactly this spawner. */
	static ASupervisor* SpawnBossAt(const AEnemySpawner* Spawner, TSubclassOf<ASupervisor> BossClass);

	/** Break one random working panel. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Panel")
	void BreakRandomPanel();

	/** Stop the night without winning. The game mode calls this when the player dies. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Shift")
	void EndShift();

	virtual void Tick(float DeltaTime) override;

protected:
	virtual void BeginPlay() override;

private:
	void TickPower(float DeltaTime);
	void TickClock(float DeltaTime);
	void StartBlackout();
	void HandleSupervisorTimer();
	void ScheduleNextBreak();
	void HandleBreakTimer();
	int32 GetHour() const;

	FRandomStream BreakStream;
	FTimerHandle BreakTimer;
	FTimerHandle SupervisorTimer;
	int32 LastHour = 0;
};
