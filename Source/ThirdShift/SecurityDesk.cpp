// Third Shift

#include "SecurityDesk.h"
#include "CameraOverlayWidget.h"
#include "EngineUtils.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "InputMappingContext.h"
#include "Kismet/GameplayStatics.h"
#include "SecurityCamera.h"
#include "ShiftManager.h"
#include "SurfaceGlow.h"
#include "ThirdShift.h"

ASecurityDesk::ASecurityDesk()
{
	PrimaryActorTick.bCanEverTick = false;
	OverlayClass = UCameraOverlayWidget::StaticClass();
}

void ASecurityDesk::BeginPlay()
{
	Super::BeginPlay();

	if (Cameras.Num() == 0)
	{
		for (TActorIterator<ASecurityCamera> It(GetWorld()); It; ++It)
		{
			Cameras.Add(*It);
		}
		Cameras.Sort([](const ASecurityCamera& A, const ASecurityCamera& B) { return A.GetName() < B.GetName(); });
	}

	if (AShiftManager* Manager = AShiftManager::GetShiftManager(this))
	{
		Manager->OnPowerOut.AddDynamic(this, &ASecurityDesk::HandlePowerOut);
	}
}

void ASecurityDesk::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	ExitCameras();
	Super::EndPlay(EndPlayReason);
}

bool ASecurityDesk::CanInteract_Implementation(const AActor* Interactor) const
{
	if (bIsViewing)
	{
		return Viewer == Interactor; // Only the person sitting here can stand up.
	}
	const AShiftManager* Manager = AShiftManager::GetShiftManager(this);
	return Cameras.Num() > 0 && !(Manager && Manager->bPowerOut);
}

void ASecurityDesk::Interact_Implementation(AActor* Interactor)
{
	if (!CanInteract_Implementation(Interactor))
	{
		return;
	}
	if (bIsViewing)
	{
		ExitCameras();
	}
	else
	{
		EnterCameras(Cast<APawn>(Interactor));
	}
}

void ASecurityDesk::EnterCameras(APawn* Pawn)
{
	APlayerController* Controller = Pawn ? Pawn->GetController<APlayerController>() : nullptr;
	if (!Controller)
	{
		return;
	}

	Viewer = Pawn;
	ViewerController = Controller;
	bIsViewing = true;

	// Unreal counts these calls, so every "true" here needs exactly one "false" in ExitCameras.
	Controller->SetIgnoreMoveInput(true);
	Controller->SetIgnoreLookInput(true);

	SetCameraKeysActive(true);
	SetCamerasInUse(true);
	if (OverlayClass && Controller->GetLocalPlayer())
	{
		CameraOverlay = CreateWidget<UCameraOverlayWidget>(Controller, OverlayClass);
		CameraOverlay->AddToViewport();
	}
	OnViewingChanged.Broadcast(true, Pawn);
	ShowCamera(Cameras.IsValidIndex(CurrentCameraIndex) ? CurrentCameraIndex : 0);
}

void ASecurityDesk::ExitCameras()
{
	if (!bIsViewing)
	{
		return;
	}
	bIsViewing = false;

	if (CameraOverlay)
	{
		CameraOverlay->RemoveFromParent();
		CameraOverlay = nullptr;
	}

	if (APlayerController* Controller = ViewerController.Get())
	{
		Controller->SetIgnoreMoveInput(false);
		Controller->SetIgnoreLookInput(false);
		SetCameraKeysActive(false);
		if (Viewer.IsValid())
		{
			Controller->SetViewTargetWithBlend(Viewer.Get(), BlendTime);
		}
	}

	SetCamerasInUse(false);
	APawn* OldViewer = Viewer.Get();
	Viewer.Reset();
	ViewerController.Reset();
	OnViewingChanged.Broadcast(false, OldViewer);
}

void ASecurityDesk::SetCameraKeysActive(bool bActive)
{
	APlayerController* Controller = ViewerController.Get();
	if (!Controller)
	{
		return;
	}

	if (const ULocalPlayer* LocalPlayer = Controller->GetLocalPlayer())
	{
		if (UEnhancedInputLocalPlayerSubsystem* Input = LocalPlayer->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>())
		{
			for (const UInputMappingContext* Context : { CameraMappingContext.Get(), CameraPadMappingContext.Get() })
			{
				if (Context && bActive)
				{
					Input->AddMappingContext(Context, CameraMappingPriority);
				}
				else if (Context)
				{
					Input->RemoveMappingContext(Context);
				}
			}
		}
	}

	if (!bActive)
	{
		DisableInput(Controller);
		return;
	}

	// The desk listens to the camera keys itself, so the guard does not need to know about them.
	const bool bFirstTime = InputComponent == nullptr;
	EnableInput(Controller);
	if (!bFirstTime)
	{
		return; // Already bound the last time someone sat down.
	}
	if (UEnhancedInputComponent* Keys = Cast<UEnhancedInputComponent>(InputComponent))
	{
		// "Started" fires once per key press, not every frame while the key is held.
		if (NextCameraAction)
		{
			Keys->BindAction(NextCameraAction, ETriggerEvent::Started, this, &ASecurityDesk::NextCamera);
		}
		if (PreviousCameraAction)
		{
			Keys->BindAction(PreviousCameraAction, ETriggerEvent::Started, this, &ASecurityDesk::PreviousCamera);
		}
	}
}

void ASecurityDesk::ShowCamera(int32 Index)
{
	if (!Cameras.IsValidIndex(Index) || !ViewerController.IsValid())
	{
		return;
	}
	CurrentCameraIndex = Index;
	ASecurityCamera* Camera = Cameras[Index];
	if (!IsValid(Camera))
	{
		UE_LOG(LogThirdShift, Warning, TEXT("%s: camera %d is missing."), *GetName(), Index);
		return;
	}
	ViewerController->SetViewTargetWithBlend(Camera, BlendTime);
	// "2D" = heard at full volume, wherever the camera is.
	UGameplayStatics::PlaySound2D(this, CameraSwitchSound);
	if (CameraOverlay)
	{
		CameraOverlay->SetCameraName(Camera->CameraName);
	}
	OnCameraChanged.Broadcast(Camera, Index);
}

void ASecurityDesk::StepCamera(int32 Direction)
{
	if (bIsViewing && Cameras.Num() > 0)
	{
		// Adding Num() first keeps the number positive. Modulo (%) then wraps around at both ends.
		ShowCamera((CurrentCameraIndex + Direction + Cameras.Num()) % Cameras.Num());
	}
}

void ASecurityDesk::NextCamera()
{
	StepCamera(1);
}

void ASecurityDesk::PreviousCamera()
{
	StepCamera(-1);
}

bool ASecurityDesk::IsViewedBy(const APawn* Pawn) const
{
	return bIsViewing && Pawn && Viewer == Pawn;
}

void ASecurityDesk::SetCamerasInUse(bool bInUse)
{
	if (AShiftManager* Manager = AShiftManager::GetShiftManager(this))
	{
		Manager->bCamerasInUse = bInUse;
	}
}

void ASecurityDesk::HandlePowerOut()
{
	ExitCameras();
	SurfaceGlow::SwitchOff(this); // The monitors go black.
}
