// Third Shift

#include "BodyPartsComponent.h"
#include "Animation/Skeleton.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "ThirdShift.h"

/** Where a bone is in the standard pose, seen from the feet. Bones are stored relative to their parent, so add them up. */
static FTransform StandardPose(const FReferenceSkeleton& Skeleton, int32 Bone)
{
	FTransform Result = FTransform::Identity;
	for (; Bone != INDEX_NONE; Bone = Skeleton.GetParentIndex(Bone))
	{
		Result = Result * Skeleton.GetRefBonePose()[Bone];
	}
	return Result;
}

void UBodyPartsComponent::BeginPlay()
{
	Super::BeginPlay();

	USkeletalMeshComponent* Body = GetOwner()->FindComponentByClass<USkeletalMeshComponent>();
	const USkeletalMesh* Asset = Body ? Body->GetSkeletalMeshAsset() : nullptr;
	if (!Asset)
	{
		return;
	}

	const FReferenceSkeleton& Skeleton = Asset->GetRefSkeleton();
	for (const FBodyPart& Part : Parts)
	{
		const int32 Bone = Skeleton.FindBoneIndex(Part.Bone);
		if (!Part.Mesh || Bone == INDEX_NONE)
		{
			UE_LOG(LogThirdShift, Warning, TEXT("%s: no bone %s, or no model for it"), *GetOwner()->GetName(), *Part.Bone.ToString());
			continue;
		}
		UStaticMeshComponent* Piece = NewObject<UStaticMeshComponent>(GetOwner());
		Piece->SetStaticMesh(Part.Mesh);
		// Only for show. Bullets and walls still use the original body.
		Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Piece->SetCanEverAffectNavigation(false);
		Piece->SetupAttachment(Body, Part.Bone);
		Piece->SetRelativeTransform(StandardPose(Skeleton, Bone).Inverse());
		Piece->RegisterComponent();
		Pieces.Add(Piece);
	}

	for (const FName Bone : HiddenBones)
	{
		Body->HideBoneByName(Bone, PBO_None);
	}
	if (bHideBody)
	{
		Body->SetVisibility(false, /*bPropagateToChildren=*/false);
		// Unreal saves work by not moving bodies nobody sees. The parts need those bones to keep moving.
		Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	}
}
