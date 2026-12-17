// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SecurityInteractable.h"
#include "SecurityDesk.generated.h"

class APlayerController;
class ASecurityCamera;
class UCameraOverlayWidget;
class UInputAction;
class UInputMappingContext;
class USoundBase;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnDeskViewingChanged, bool, bViewing, APawn*, Viewer);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnDeskCameraChanged, ASecurityCamera*, Camera, int32, Index);

/**
 * The security desk. E sits down and shows the cameras, A/D switches camera, E again stands up.
 * Watching costs extra power, and the desk is dead once the power is out.
 */
UCLASS(Blueprintable)
class THIRDSHIFT_API ASecurityDesk : public AActor, public ISecurityInteractable
{
	GENERATED_BODY()

public:
	ASecurityDesk();

	/** The cameras in the order A/D goes through them. Leave empty to use every camera in the level. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "ThirdShift|Desk")
	TArray<TObjectPtr<ASecurityCamera>> Cameras;

	/** The desk reopens on the camera you watched last. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Desk")
	int32 CurrentCameraIndex = 0;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Desk")
	bool bIsViewing = false;

	/** Seconds the view takes to move to another camera. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Desk", meta = (ClampMin = "0"))
	float BlendTime = 0.2f;

	/** A burst of static each time the view changes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Sound")
	TObjectPtr<USoundBase> CameraSwitchSound;

	/** Drawn on screen while watching. Use WBP_CameraOverlay here, or leave the plain built-in one. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ThirdShift|Desk")
	TSubclassOf<UCameraOverlayWidget> OverlayClass;

	/** Extra key bindings that are only active while watching (IMC_Cameras). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Input")
	TObjectPtr<UInputMappingContext> CameraMappingContext;

	/** The same for a controller (LB/RB), in a context of our own, so Oscar's IMC_Cameras stays as it is. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Input")
	TObjectPtr<UInputMappingContext> CameraPadMappingContext;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Input")
	TObjectPtr<UInputAction> NextCameraAction;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Input")
	TObjectPtr<UInputAction> PreviousCameraAction;

	/** Higher than the walking keys, so A/D change camera instead of moving. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Input")
	int32 CameraMappingPriority = 10;

	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Desk")
	FOnDeskViewingChanged OnViewingChanged;

	UPROPERTY(BlueprintAssignable, Category = "ThirdShift|Desk")
	FOnDeskCameraChanged OnCameraChanged;

	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Desk")
	void NextCamera();

	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Desk")
	void PreviousCamera();

	/** Stand up and give the player their own view back. Safe to call at any time. */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Desk")
	void ExitCameras();

	UFUNCTION(BlueprintPure, Category = "ThirdShift|Desk")
	bool IsViewedBy(const APawn* Pawn) const;

	// ISecurityInteractable
	virtual void Interact_Implementation(AActor* Interactor) override;
	virtual void StopInteract_Implementation(AActor* Interactor) override {} // Nothing to hold here.
	virtual bool CanInteract_Implementation(const AActor* Interactor) const override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void EnterCameras(APawn* Pawn);
	void ShowCamera(int32 Index);
	void StepCamera(int32 Direction);
	void SetCamerasInUse(bool bInUse);
	void SetCameraKeysActive(bool bActive);

	UFUNCTION()
	void HandlePowerOut();

	UPROPERTY()
	TObjectPtr<UCameraOverlayWidget> CameraOverlay;

	TWeakObjectPtr<APawn> Viewer;
	TWeakObjectPtr<APlayerController> ViewerController;
};
