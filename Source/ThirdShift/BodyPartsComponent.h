// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "BodyPartsComponent.generated.h"

class USkeletalMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;

/** One model that hangs on one bone. */
USTRUCT(BlueprintType)
struct FBodyPart
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Body")
	TObjectPtr<UStaticMesh> Mesh;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Body")
	FName Bone;
};

/**
 * Dresses a character: uniforms, other heads, or a whole new body made of stiff parts. The skeleton underneath keeps
 * moving as always, so every animation still works.
 *
 * Model each part where it belongs on the character in its standard pose, with the pivot between the feet. This
 * component works out by itself how the part hangs on its bone.
 */
UCLASS(ClassGroup = "ThirdShift", meta = (BlueprintSpawnableComponent))
class THIRDSHIFT_API UBodyPartsComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Body")
	TArray<FBodyPart> Parts;

	/** Bones of the original body that disappear, together with everything below them. Such as "head". */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Body")
	TArray<FName> HiddenBones;

	/** Show only the parts and not the original body. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ThirdShift|Body")
	bool bHideBody = false;

	/** The models made from Parts, in the same order. */
	UPROPERTY(BlueprintReadOnly, Category = "ThirdShift|Body")
	TArray<TObjectPtr<UStaticMeshComponent>> Pieces;

protected:
	virtual void BeginPlay() override;
};
