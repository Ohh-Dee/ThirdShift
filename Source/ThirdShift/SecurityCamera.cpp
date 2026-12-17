// Third Shift

#include "SecurityCamera.h"

ASecurityCamera::ASecurityCamera()
{
	PrimaryActorTick.bCanEverTick = false;
	CameraName = NSLOCTEXT("SecurityCamera", "DefaultName", "CAM 01");
}
