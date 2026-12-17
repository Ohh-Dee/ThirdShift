// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SecurityCamera.generated.h"

/**
 * A camera on the wall that the desk can look through.
 *
 * The Blueprint child holds the mesh and one Camera component. Unreal finds that component by
 * itself when the player's view moves to this actor, so there is nothing to connect.
 */
UCLASS(Blueprintable)
class THIRDSHIFT_API ASecurityCamera : public AActor
{
	GENERATED_BODY()

public:
	ASecurityCamera();

	/** The name shown on the screen, such as "CAM 01 - LOBBY". */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Camera")
	FText CameraName;
};
