// Third Shift

#include "Scatter.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"

AScatter::AScatter()
{
	PrimaryActorTick.bCanEverTick = false;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	RootComponent->SetMobility(EComponentMobility::Static);
}

void AScatter::AddCopies(UStaticMesh* Model, const TArray<FTransform>& Places, bool bSolid, bool bShadow, float CullDistance)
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
	Copies->SetCollisionProfileName(bSolid ? TEXT("BlockAll") : TEXT("NoCollision"));
	Copies->SetCanEverAffectNavigation(bSolid);
	Copies->SetCastShadow(bShadow);
	if (CullDistance > 0.f)
	{
		Copies->SetCullDistances(CullDistance * 0.8f, CullDistance);
	}
	AddInstanceComponent(Copies);
	Copies->RegisterComponent();
	Copies->AddInstances(Places, /*bShouldReturnIndices=*/false);
}
