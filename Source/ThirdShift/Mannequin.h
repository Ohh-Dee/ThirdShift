// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "ShiftEnemy.h"
#include "Mannequin.generated.h"

/**
 * A wooden mannequin. It stands perfectly still while the player looks at it, and comes fast when they look away.
 * The brain is the normal one. While watched, time simply stops for this one character.
 */
UCLASS(Blueprintable)
class THIRDSHIFT_API AMannequin : public AShiftEnemy
{
	GENERATED_BODY()

public:
	AMannequin();

	/** How far from the middle of the screen still counts as looking, in degrees. The camera shows about 45 to each side. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Mannequin")
	float WatchAngle = 48.f;

	/** Off = it behaves like any other enemy. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Mannequin")
	bool bFreezesWhenWatched = true;

	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Mannequin")
	bool bWatched = false;

	virtual void Tick(float DeltaTime) override;

protected:
	virtual void Die() override;

private:
	bool IsWatched() const;
	void SetWatched(bool bNewWatched);
};
