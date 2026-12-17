// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace SurfaceGlow
{
	/**
	 * Change how one surface of an actor's meshes glows, such as a lamp that turns from green to red.
	 * Slot is the surface's name in the mesh ("LightStatus"). Meshes without that surface are skipped.
	 */
	inline void Set(const AActor* Actor, FName Slot, float Strength, const FLinearColor* Color = nullptr)
	{
		TInlineComponentArray<UStaticMeshComponent*> Meshes(Actor);
		for (UStaticMeshComponent* Mesh : Meshes)
		{
			const int32 Index = Mesh->GetMaterialIndex(Slot);
			if (Index == INDEX_NONE)
			{
				continue;
			}
			// A "dynamic" instance is a private copy of the material. Without it, every lamp in the game would change.
			UMaterialInstanceDynamic* Material = Mesh->CreateDynamicMaterialInstance(Index);
			if (Material)
			{
				Material->SetScalarParameterValue(TEXT("EmissiveStrength"), Strength);
				if (Color)
				{
					Material->SetVectorParameterValue(TEXT("EmissiveColor"), *Color);
				}
			}
		}
	}
}
