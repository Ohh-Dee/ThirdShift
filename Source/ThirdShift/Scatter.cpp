// Third Shift

#include "Scatter.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"

AScatter::AScatter()
{
	PrimaryActorTick.bCanEverTick = false;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	RootComponent->SetMobility(EComponentMobility::Static);
}

void AScatter::AddCopies(UStaticMesh* Model, const TArray<FTransform>& Places, bool bSolid, bool bShadow, float CullDistance, UMaterialInterface* Material, bool bShadowOnly)
{
	if (!Model || Places.Num() == 0)
	{
		return;
	}
	UHierarchicalInstancedStaticMeshComponent* Copies = NewObject<UHierarchicalInstancedStaticMeshComponent>(this, NAME_None, RF_Transactional);
	Copies->CreationMethod = EComponentCreationMethod::Instance; // Saved in the level together with the actor.
	Copies->SetMobility(EComponentMobility::Static);
	Copies->SetupAttachment(RootComponent);
	Copies->SetStaticMesh(Model);
	for (int32 i = 0; Material && i < Model->GetStaticMaterials().Num(); ++i)
	{
		Copies->SetMaterial(i, Material);
	}
	Copies->SetCollisionProfileName(bSolid ? TEXT("BlockAll") : TEXT("NoCollision"));
	Copies->SetCanEverAffectNavigation(bSolid);
	Copies->SetCastShadow(bShadow || bShadowOnly);
	if (bShadowOnly)
	{
		// Hidden, but its shadow still falls (Cast Hidden Shadow).
		Copies->SetHiddenInGame(true);
		Copies->bCastHiddenShadow = true;
		Copies->SetCollisionProfileName(TEXT("NoCollision"));
		Copies->SetCanEverAffectNavigation(false);
	}
	if (CullDistance > 0.f)
	{
		Copies->SetCullDistances(CullDistance * 0.8f, CullDistance);
	}
	AddInstanceComponent(Copies);
	Copies->RegisterComponent();
	Copies->AddInstances(Places, /*bShouldReturnIndices=*/false);
}
