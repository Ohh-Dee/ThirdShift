// Third Shift

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "GuardCharacter.h"
#include "HealthPickup.h"
#include "EnemySpawner.h"
#include "Kismet/GameplayStatics.h"
#include "LostPlace.h"
#include "SafeDoor.h"
#include "Weapon.h"
#include "WeaponWall.h"
#include "SecurityDesk.h"
#include "GameFramework/Character.h"
#include "ShiftEnemy.h"
#include "Supervisor.h"
#include "ShiftManager.h"
#include "ShiftRoom.h"
#include "ThirdShiftPlayerController.h"
#include "MenuWidget.h"
#include "Engine/DamageEvents.h"
#include "EngineUtils.h"
#include "Tests/AutomationCommon.h"
#include "ShaderCompiler.h"
#include "UnrealClient.h"

extern ENGINE_API float GAverageMS; // The engine keeps it, but lists it in no header.

// Not a real test: it takes pictures of a level. Use it through Tools/screenshot.sh.
// It only runs in the game itself (ClientContext), so the normal test run skips it.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FScreenshotTool, "ThirdShift.Screenshots", EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)
bool FScreenshotTool::RunTest(const FString&)
{
	FString Map, Views;
	FParse::Value(FCommandLine::Get(), TEXT("ShotMap="), Map);
	FParse::Value(FCommandLine::Get(), TEXT("ShotViews="), Views, false);

	AutomationOpenMap(Map);
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(8.f)); // Shaders and textures need time to load.

	TArray<FString> List;
	Views.ParseIntoArray(List, TEXT(";"));
	for (int32 i = 0; i < List.Num(); ++i)
	{
		const FString View = List[i];
		ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([View]()
		{
			UWorld* World = AutomationCommon::GetAnyGameWorld();
			APlayerController* Controller = World->GetFirstPlayerController();
			if (View == TEXT("player"))
			{
				Controller->SetViewTarget(Controller->GetPawn());
				return true;
			}
			if (View == TEXT("shift"))
			{
				for (TActorIterator<AShiftRoom> It(World); It; ++It)
				{
					It->ShiftToRandom();
				}
				return true;
			}
			// "variant2" = show version 2 of the shift rooms.
			if (View.StartsWith(TEXT("variant")))
			{
				for (TActorIterator<AShiftRoom> It(World); It; ++It)
				{
					It->ShowVariant(FCString::Atoi(*View.RightChop(7)));
				}
				return true;
			}
			// Put an enemy or the Supervisor in front of the player.
			if (View == TEXT("enemy") || View == TEXT("boss"))
			{
				AShiftManager* Manager = AShiftManager::GetShiftManager(World);
				const TActorIterator<AEnemySpawner> Spawner(World);
				UClass* Class = View == TEXT("boss") ? Manager->SupervisorClass.Get() : Spawner->EnemyClass.Get();
				const FVector Side = View == TEXT("boss") ? FVector(300, 70, 12) : FVector(300, -70, 2);
				World->SpawnActor<AShiftEnemy>(Class, Controller->GetPawn()->GetActorLocation() + Side, FRotator(0, 180, 0));
				return true;
			}
			if (View == TEXT("pause"))
			{
				Cast<AThirdShiftPlayerController>(Controller)->SetNightPaused(true);
				return true;
			}
			if (View == TEXT("settings"))
			{
				AThirdShiftPlayerController* Player = Cast<AThirdShiftPlayerController>(Controller);
				Player->SetNightPaused(true);
				if (Player->PauseMenu)
				{
					Player->PauseMenu->OpenSettings();
				}
				return true;
			}
			if (View == TEXT("resume"))
			{
				Cast<AThirdShiftPlayerController>(Controller)->SetNightPaused(false);
				return true;
			}
			// "hurt" = a hit of 10, and time nearly stops, so the picture shows the red edge.
			if (View == TEXT("hurt"))
			{
				Controller->GetPawn()->TakeDamage(10.f, FDamageEvent(), nullptr, nullptr);
				UGameplayStatics::SetGlobalTimeDilation(World, 0.001f);
				return true;
			}
			if (View == TEXT("die"))
			{
				Controller->GetPawn()->TakeDamage(1000.f, FDamageEvent(), nullptr, nullptr);
				return true;
			}
			if (View == TEXT("win"))
			{
				AShiftManager* Manager = AShiftManager::GetShiftManager(World);
				Manager->ElapsedTime = Manager->ShiftLengthSeconds;
				return true;
			}
			if (View == TEXT("god"))
			{
				Controller->GetPawn()->SetCanBeDamaged(false); // Or the hunters end the photo session.
				return true;
			}
			// "givesmg" = he picks up the SMG. "armory" = every gun he has, and the SMG, hang on the weapon wall.
			if (View == TEXT("givesmg") || View == TEXT("armory"))
			{
				UClass* Smg = LoadClass<AWeapon>(nullptr, TEXT("/Game/ThirdShift/Generated/Blueprints/BP_NightSMG.BP_NightSMG_C"));
				AGuardCharacter* Guard = Cast<AGuardCharacter>(Controller->GetPawn());
				if (View == TEXT("givesmg"))
				{
					Guard->GiveWeapon(Smg);
				}
				for (TActorIterator<AWeaponWall> It(World); It && View == TEXT("armory"); ++It)
				{
					It->Stored = { Guard->GetEquippedWeapon()->GetClass(), Smg };
					for (int32 i = 0; i < 3; ++i)
					{
						if (Guard->GetEquippedIndex() != i)
						{
							Guard->EquipWeapon(i);
							if (AWeapon* Other = Guard->GetEquippedWeapon())
							{
								It->Stored.Insert(Other->GetClass(), 0);
							}
						}
					}
					It->RefreshGuns();
				}
				return true;
			}
			// "weapon1" to "weapon3" = he takes that gun in hand. The log then says where every gun hangs.
			if (View.StartsWith(TEXT("weapon")))
			{
				AGuardCharacter* Guard = Cast<AGuardCharacter>(Controller->GetPawn());
				Guard->EquipWeapon(FCString::Atoi(*View.RightChop(6)) - 1);
				if (const AWeapon* Held = Guard->GetEquippedWeapon())
				{
					// Where the right palm is, seen from the gun's grip (its pivot): to line up a gun with the hand.
					const FVector Palm = (Guard->GetMesh()->GetSocketLocation(TEXT("hand_r")) + Guard->GetMesh()->GetSocketLocation(TEXT("middle_01_r"))) * 0.5f;
					const FVector Left = Guard->GetMesh()->GetSocketLocation(TEXT("hand_l"));
					UE_LOG(LogTemp, Display, TEXT("GRIP %s: right palm at %s, left hand at %s, in the gun's own space"), *Held->GetName(),
						*Held->GetModel()->GetComponentTransform().InverseTransformPosition(Palm).ToString(),
						*Held->GetModel()->GetComponentTransform().InverseTransformPosition(Left).ToString());
				}
				for (TActorIterator<AWeapon> It(World); It; ++It)
				{
					UE_LOG(LogTemp, Display, TEXT("WEAPON %s at %s, %.0f cm from the guard, socket %s"), *It->GetName(), *It->GetActorLocation().ToString(),
						FVector::Dist(It->GetActorLocation(), Guard->GetActorLocation()), *It->GetAttachParentSocketName().ToString());
				}
				return true;
			}
			// "ground" = the log says whether his steps sound soft (snow, soil) or hard here.
			if (View == TEXT("ground"))
			{
				const AGuardCharacter* Guard = Cast<AGuardCharacter>(Controller->GetPawn());
				UE_LOG(LogTemp, Display, TEXT("GROUND at %s: %s"), *Guard->GetActorLocation().ToCompactString(), Guard->IsOnSoftGround() ? TEXT("soft") : TEXT("hard"));
				return true;
			}
			if (View == TEXT("aim") || View == TEXT("noaim"))
			{
				Cast<AGuardCharacter>(Controller->GetPawn())->SetAiming(View == TEXT("aim"));
				return true;
			}
			if (View == TEXT("flashlight"))
			{
				Cast<AGuardCharacter>(Controller->GetPawn())->ToggleFlashlight();
				return true;
			}
			if (View == TEXT("fire"))
			{
				Cast<AGuardCharacter>(Controller->GetPawn())->Fire();
				UGameplayStatics::SetGlobalTimeDilation(World, 0.001f); // Nearly stop time, or the flash is gone before the picture.
				return true;
			}
			// "shootat:x,y,z" = the gun in his hand fires once straight at that spot, from 70 cm away (holes, things that break).
			if (View.StartsWith(TEXT("shootat:")))
			{
				TArray<FString> Part;
				View.RightChop(8).ParseIntoArray(Part, TEXT(","));
				const FVector Target(FCString::Atof(*Part[0]), FCString::Atof(*Part[1]), FCString::Atof(*Part[2]));
				AGuardCharacter* Guard = Cast<AGuardCharacter>(Controller->GetPawn());
				const FVector Start = Target + (Guard->GetActorLocation() + FVector(0, 0, 60) - Target).GetSafeNormal() * 70.f;
				if (AWeapon* Gun = Guard->GetEquippedWeapon())
				{
					Gun->Fire(Start, (Target - Start).GetSafeNormal());
				}
				return true;
			}
			if (View == TEXT("doors"))
			{
				for (TActorIterator<ASafeDoor> It(World); It; ++It)
				{
					It->SetClosed(!It->bClosed);
				}
				return true;
			}
			// "lost1" = take the player to lost place 1, as a repair would.
			if (View.StartsWith(TEXT("lost")))
			{
				int32 Number = FCString::Atoi(*View.RightChop(4));
				for (TActorIterator<ALostPlace> It(World); It; ++It)
				{
					It->Leave();
				}
				for (TActorIterator<ALostPlace> It(World); It; ++It)
				{
					if (Number-- == 0)
					{
						Controller->GetPawn()->SetActorLocation(FVector(2000, 540, 92));
						Controller->SetControlRotation(FRotator(0, -90, 0));
						It->Enter(Cast<AGuardCharacter>(Controller->GetPawn()), FTransform(FRotator(0, 90, 0), FVector(2000, 410, 140)), 0, TActorIterator<AShiftRoom>(World)->Variants[0]);
						break;
					}
				}
				return true;
			}
			// "go:x,y,z" moves the player. "show:BP_Name,x,y,z,yaw" puts a character there that only stands.
			if (View.StartsWith(TEXT("go:")) || View.StartsWith(TEXT("show:")))
			{
				TArray<FString> Part;
				View.RightChop(View.Find(TEXT(":")) + 1).ParseIntoArray(Part, TEXT(","));
				const int32 At = Part.Num() >= 5 ? 1 : 0;
				const FVector Spot(FCString::Atof(*Part[At]), FCString::Atof(*Part[At + 1]), FCString::Atof(*Part[At + 2]));
				if (At == 0)
				{
					Controller->GetPawn()->TeleportTo(Spot, FRotator::ZeroRotator, false, true);
					return true;
				}
				UClass* Class = LoadClass<AActor>(nullptr, *FString::Printf(TEXT("/Game/ThirdShift/Generated/Blueprints/%s.%s_C"), *Part[0], *Part[0]));
				AActor* Shown = Class ? World->SpawnActor<AActor>(Class, Spot, FRotator(0, FCString::Atof(*Part[4]), 0)) : nullptr;
				if (ACharacter* Person = Cast<ACharacter>(Shown))
				{
					if (AController* Brain = Person->GetController())
					{
						Brain->SetActorTickEnabled(false);
					}
				}
				if (AHealthPickup* Pickup = Cast<AHealthPickup>(Shown))
				{
					Pickup->SetAvailable(true); // Not left to chance in a picture.
				}
				return true;
			}
			if (View == TEXT("shoulder"))
			{
				Cast<AGuardCharacter>(Controller->GetPawn())->SwitchShoulder();
				return true;
			}
			// "look-20,90" = the player looks 20 degrees down, toward 90.
			if (View.StartsWith(TEXT("look")))
			{
				FString Pitch, Yaw;
				View.RightChop(4).Split(TEXT(","), &Pitch, &Yaw);
				Controller->SetControlRotation(FRotator(FCString::Atof(*Pitch), FCString::Atof(*Yaw), 0.f));
				return true;
			}
			if (View == TEXT("break"))
			{
				AShiftManager::GetShiftManager(World)->BreakRandomPanel();
				return true;
			}
			if (View == TEXT("desk"))
			{
				for (TActorIterator<ASecurityDesk> It(World); It; ++It)
				{
					ISecurityInteractable::Execute_Interact(*It, Controller->GetPawn());
				}
				return true;
			}
			if (View == TEXT("blackout"))
			{
				AShiftManager::GetShiftManager(World)->Power = 0.f;
				return true;
			}
			// x,y,z,pitch,yaw
			TArray<FString> N;
			View.ParseIntoArray(N, TEXT(","));
			if (N.Num() == 5)
			{
				const FVector Location(FCString::Atof(*N[0]), FCString::Atof(*N[1]), FCString::Atof(*N[2]));
				const FRotator Rotation(FCString::Atof(*N[3]), FCString::Atof(*N[4]), 0.f);
				ACameraActor* Camera = World->SpawnActor<ACameraActor>(Location, Rotation);
				Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
				Controller->SetViewTarget(Camera);
			}
			return true;
		}));
		ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(0.5f));
		ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([]()
		{
#if WITH_EDITOR
			// New materials are grey checkers until their shaders are ready.
			if (GShaderCompilingManager)
			{
				GShaderCompilingManager->FinishAllCompilation();
			}
#endif
			return true;
		}));
		ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(3.f)); // Lumen's light needs a moment to settle.
		ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([i]()
		{
			UE_LOG(LogTemp, Display, TEXT("SPEED shot%d: %.1f ms per frame"), i, GAverageMS);
			FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("NightShots/shot%d.png"), i), true, false);
			return true;
		}));
		ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(1.f));
	}
	return true;
}

#endif
