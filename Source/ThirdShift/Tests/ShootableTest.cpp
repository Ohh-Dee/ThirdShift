// Third Shift

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Components/StaticMeshComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Kismet/GameplayStatics.h"
#include "ShootableProp.h"
#include "TestWorld.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShootableTest, "ThirdShift.Props.Shootable", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FShootableTest::RunTest(const FString&)
{
	FTestWorld World;
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	AStaticMeshActor* Floor = World.Spawn<AStaticMeshActor>(FVector(0, 0, -50));
	Floor->GetStaticMeshComponent()->SetStaticMesh(Cube);
	Floor->SetActorScale3D(FVector(20, 20, 1));

	AShootableProp* Pane = World.Spawn<AShootableProp>(FVector(0, 0, 150));
	Pane->Mesh->SetStaticMesh(Cube);
	Pane->Health = 2.f;
	Pane->bStillBlocksPawns = true;
	Pane->ShardMeshes = { Cube };
	Pane->ShardCount = 5;
	Pane->ShardLife = 1.f;
	World.BeginPlay();

	FHitResult Hit;
	UGameplayStatics::ApplyPointDamage(Pane, 1.f, FVector(1, 0, 0), Hit, nullptr, nullptr, nullptr);
	TestFalse(TEXT("One pellet is not enough"), Pane->bBroken);
	UGameplayStatics::ApplyPointDamage(Pane, 1.f, FVector(1, 0, 0), Hit, nullptr, nullptr, nullptr);
	TestTrue(TEXT("Two are"), Pane->bBroken);
	TestFalse(TEXT("Glass without a broken model is gone"), Pane->Mesh->IsVisible());
	TestEqual(TEXT("Bodies still bump into it"), Pane->Mesh->GetCollisionResponseToChannel(ECC_Pawn), ECR_Block);
	TestEqual(TEXT("Eyes see through"), Pane->Mesh->GetCollisionResponseToChannel(ECC_Visibility), ECR_Ignore);

	TInlineComponentArray<UStaticMeshComponent*> Pieces(Pane);
	TestEqual(TEXT("Shards fly"), Pieces.Num(), 1 + 5);
	World.Advance(0.6f);
	bool bFell = true;
	for (UStaticMeshComponent* Piece : Pieces)
	{
		bFell &= Piece == Pane->Mesh || Piece->GetComponentLocation().Z < 150.f;
	}
	TestTrue(TEXT("Shards fall"), bFell);
	World.Advance(0.6f);
	TInlineComponentArray<UStaticMeshComponent*> Left(Pane);
	TestEqual(TEXT("Shards are cleaned up"), Left.Num(), 1);

	UGameplayStatics::ApplyPointDamage(Pane, 5.f, FVector(1, 0, 0), Hit, nullptr, nullptr, nullptr);
	TestTrue(TEXT("Breaks only once"), Pane->bBroken);
	return true;
}

#endif
