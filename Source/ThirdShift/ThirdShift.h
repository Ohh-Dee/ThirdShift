// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "Engine/EngineTypes.h"

/** Our own log category. Filter the Output Log by "LogThirdShift" to see only this game's messages. */
DECLARE_LOG_CATEGORY_EXTERN(LogThirdShift, Log, All);

/**
 * The "Weapon" trace channel from Project Settings > Collision. Bullets use it, so they fly through an
 * enemy's capsule and hit the body itself, which tells us which bone was hit.
 */
inline constexpr ECollisionChannel TraceChannel_Weapon = ECC_GameTraceChannel1;
