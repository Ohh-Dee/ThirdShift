// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Scatter.generated.h"

class UMaterialInterface;
class UStaticMesh;

/**
 * Many copies of a few models: grass, shrubs, trees, rubble. The graphics card draws all copies of one model in one go,
 * so a thousand plants cost about as much as a handful of separate actors. The level scripts fill it.
 */
UCLASS()
class THIRDSHIFT_API AScatter : public AActor
{
	GENERATED_BODY()

public:
	AScatter();

	/**
	 * Add copies of a model. Places are relative to this actor.
	 * Material: use this one everywhere on the model, or leave it empty for its own.
	 * CullDistance: not drawn beyond this, in cm. 0 = always drawn. bSolid: blocks walking and bullets.
	 * bShadowOnly: never seen, only its shadow. A cheap Nanite stand-in casts the shadow of a model that is not Nanite (10.10).
	 */
	UFUNCTION(BlueprintCallable, Category = "ThirdShift|Scatter")
	void AddCopies(UStaticMesh* Model, const TArray<FTransform>& Places, bool bSolid, bool bShadow, float CullDistance, UMaterialInterface* Material = nullptr,
		bool bShadowOnly = false);
};
