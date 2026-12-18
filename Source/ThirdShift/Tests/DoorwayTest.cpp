// Third Shift

#include "Misc/AutomationTest.h"
#include "GameFramework/Character.h"

#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR

#include "AIController.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GuardCharacter.h"
#include "Kismet/GameplayStatics.h"
#include "ShiftEnemy.h"
#include "Tests/AutomationCommon.h"

/** Walks like a player holding W, and remembers the height and everything it touched. */
struct FWalk
{
	FVector From, To;
	float MinZ = 1e6f, MaxZ = -1e6f, MinSpeed = 1e6f;
	double Start = 0.0;
	bool bArrived = false;
	TSet<FString> Touched;
	float CameraBack = -1.f, CameraSide = 0.f, WorstJump = 0.f;
};

// Both safe doors must be open ways: for the player, and for the enemies.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FDoorwayTest, "ThirdShift.Level.Doorways", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FDoorwayTest::RunTest(const FString&)
{
	AutomationOpenMap(TEXT("/Game/ThirdShift/Maps/L_Night_Systems"));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(3.f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([]()
	{
		// Nobody else may stand in the way.
		for (TActorIterator<AShiftEnemy> It(AutomationCommon::GetAnyGameWorld()); It; ++It)
		{
			It->Destroy();
		}
		return true;
	}));

	const TArray<TPair<FVector, FVector>> Ways = {
		{ FVector(200, 300, 92), FVector(-200, 300, 92) }, { FVector(-400, 740, 92), FVector(-400, 420, 92) },
		{ FVector(200, 325, 92), FVector(-200, 290, 92) }, { FVector(400, 200, 92), FVector(400, -200, 92) } };
	for (int32 i = 0; i < Ways.Num(); ++i)
	{
		TSharedRef<FWalk> Walk = MakeShared<FWalk>();
		Walk->From = Ways[i].Key;
		Walk->To = Ways[i].Value;
		ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([Walk]()
		{
			APawn* Guard = UGameplayStatics::GetPlayerPawn(AutomationCommon::GetAnyGameWorld(), 0);
			Guard->TeleportTo(Walk->From, (Walk->To - Walk->From).Rotation(), false, true);
			Guard->GetController()->SetControlRotation((Walk->To - Walk->From).Rotation()); // The camera behind, as when playing.
			// Full speed at once: this test is about the doorways, not about how long the guard needs to get going (see 9.6).
			if (ACharacter* Body = Cast<ACharacter>(Guard))
			{
				Body->GetCharacterMovement()->MaxAcceleration = 4000.f;
			}
			return true;
		}));
		ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(0.5f));
		ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, Walk, i]()
		{
			UWorld* World = AutomationCommon::GetAnyGameWorld();
			ACharacter* Guard = Cast<ACharacter>(UGameplayStatics::GetPlayerPawn(World, 0));
			const FVector Spot = Guard->GetActorLocation();
			if (Walk->Start == 0.0)
			{
				Walk->Start = World->GetTimeSeconds();
			}
			Guard->AddMovementInput((Walk->To - Spot).GetSafeNormal2D());
			Walk->MinZ = FMath::Min(Walk->MinZ, Spot.Z);
			Walk->MaxZ = FMath::Max(Walk->MaxZ, Spot.Z);
			// Where the camera is, seen from the guard. A jump of this between two frames is the bump the player feels.
			const FRotator View = Guard->GetControlRotation();
			const FVector Eye = View.UnrotateVector(Cast<AGuardCharacter>(Guard)->Camera->GetComponentLocation() - Spot);
			if (Walk->CameraBack >= 0.f)
			{
				Walk->WorstJump = FMath::Max(Walk->WorstJump, (FMath::Abs(-Eye.X - Walk->CameraBack) + FMath::Abs(Eye.Y - Walk->CameraSide)) / World->GetDeltaSeconds());
			}
			Walk->CameraBack = -Eye.X;
			Walk->CameraSide = Eye.Y;
			if (FVector::Dist2D(Spot, (Walk->From + Walk->To) / 2) < 70.f)
			{
				Walk->MinSpeed = FMath::Min(Walk->MinSpeed, Guard->GetVelocity().Size2D());
				TArray<FHitResult> Hits;
				FCollisionQueryParams Params;
				Params.AddIgnoredActor(Guard);
				World->SweepMultiByProfile(Hits, Spot, Spot + (Walk->To - Spot).GetSafeNormal2D() * 20.f, FQuat::Identity, TEXT("Pawn"), FCollisionShape::MakeCapsule(35.f, 90.f), Params);
				for (const FHitResult& Hit : Hits)
				{
					Walk->Touched.Add(FString::Printf(TEXT("%s.%s%s"), *GetNameSafe(Hit.GetActor()), *GetNameSafe(Hit.GetComponent()), Hit.bBlockingHit ? TEXT(" BLOCKS") : TEXT("")));
				}
			}
			Walk->bArrived = FVector::Dist2D(Spot, Walk->To) < 40.f;
			if (!Walk->bArrived && World->GetTimeSeconds() - Walk->Start < 6.0)
			{
				return false;
			}
			AddInfo(FString::Printf(TEXT("DOORWAY %d: height %.1f to %.1f, slowest %.0f, camera jump %.0f cm/s, touched %s"), i, Walk->MinZ, Walk->MaxZ, Walk->MinSpeed, Walk->WorstJump, *FString::Join(Walk->Touched, TEXT(", "))));
			TestTrue(FString::Printf(TEXT("The player gets through doorway %d"), i), Walk->bArrived);
			TestTrue(FString::Printf(TEXT("No bump in doorway %d"), i), Walk->MaxZ - Walk->MinZ < 1.5f && Walk->MinSpeed > 250.f);
			TestTrue(FString::Printf(TEXT("The camera glides through doorway %d (%.0f cm/s)"), i, Walk->WorstJump), Walk->WorstJump < 300.f);
			return true;
		}));
	}

	// Enemies must see the player inside, and bullets must fly, straight through the open doors.
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this]()
	{
		const UWorld* World = AutomationCommon::GetAnyGameWorld();
		for (const ECollisionChannel Channel : { ECC_Visibility, ECC_GameTraceChannel1 })
		{
			TestFalse(TEXT("Free sight and fire through the hub door"), World->LineTraceTestByChannel(FVector(200, 300, 150), FVector(-200, 300, 150), Channel, FCollisionQueryParams(NAME_None, false, UGameplayStatics::GetPlayerPawn(World, 0))));
			TestFalse(TEXT("Free sight and fire through the archive door"), World->LineTraceTestByChannel(FVector(-400, 750, 150), FVector(-400, 450, 150), Channel, FCollisionQueryParams(NAME_None, false, UGameplayStatics::GetPlayerPawn(World, 0))));
		}
		return true;
	}));

	// Now something that finds its own way, into the office.
	for (const FVector& Outside : { FVector(300, 300, 92), FVector(-400, 800, 92) })
	{
		TSharedRef<TWeakObjectPtr<AShiftEnemy>> Enemy = MakeShared<TWeakObjectPtr<AShiftEnemy>>();
		ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([Enemy, Outside]()
		{
			UWorld* World = AutomationCommon::GetAnyGameWorld();
			UGameplayStatics::GetPlayerPawn(World, 0)->TeleportTo(FVector(2000, 800, 92), FRotator::ZeroRotator, false, true);
			UClass* Zombie = LoadClass<AShiftEnemy>(nullptr, TEXT("/Game/ThirdShift/Generated/Blueprints/BP_NightEnemy.BP_NightEnemy_C"));
			*Enemy = World->SpawnActor<AShiftEnemy>(Zombie, Outside, FRotator::ZeroRotator);
			AAIController* Brain = Cast<AAIController>((*Enemy)->GetController());
			Brain->SetActorTickEnabled(false); // Only walk.
			(*Enemy)->GetCharacterMovement()->MaxWalkSpeed = 250.f;
			Brain->MoveToLocation(FVector(-400, 400, 0), 60.f);
			return true;
		}));
		ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(6.f));
		ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, Enemy, Outside]()
		{
			const FVector Spot = Enemy->IsValid() ? (*Enemy)->GetActorLocation() : FVector::ZeroVector;
			TestTrue(FString::Printf(TEXT("A zombie from %s walks into the office (it is at %s)"), *Outside.ToCompactString(), *Spot.ToCompactString()), FVector::Dist2D(Spot, FVector(-400, 400, 0)) < 130.f);
			if (Enemy->IsValid())
			{
				(*Enemy)->Destroy();
			}
			return true;
		}));
	}
	// The next test goes on in this same level, so put the guard back where the night starts.
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([]()
	{
		APawn* Guard = UGameplayStatics::GetPlayerPawn(AutomationCommon::GetAnyGameWorld(), 0);
		Guard->TeleportTo(FVector(-250, 300, 92), FRotator(0, 180, 0), false, true);
		Guard->GetController()->SetControlRotation(FRotator(0, 180, 0));
		return true;
	}));
	return true;
}

#endif
