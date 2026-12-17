// Third Shift

#include "SafeDoor.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/Pawn.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "PawnSensor.h"
#include "ShiftManager.h"
#include "SurfaceGlow.h"

ASafeDoor::ASafeDoor()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false; // Only ticks while the slab moves.

	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	Slab = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Slab"));
	Slab->SetupAttachment(RootComponent);
	Slab->SetMobility(EComponentMobility::Movable);
	Slab->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Slab->SetCanEverAffectNavigation(true); // Enemies must not plan a path through a closed door.
	Slab->SetRelativeLocation(FVector(0.f, 0.f, OpenHeight));

	Button = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Button"));
	Button->SetupAttachment(RootComponent);
	Button->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Button->SetCanEverAffectNavigation(false);

	Doorway = CreateDefaultSubobject<UBoxComponent>(TEXT("Doorway"));
	Doorway->SetupAttachment(RootComponent);
	Doorway->SetBoxExtent(FVector(25.f, 50.f, 100.f));
	Doorway->SetRelativeLocation(FVector(0.f, 0.f, 105.f));
	MakePawnSensor(Doorway);
}

void ASafeDoor::BeginPlay()
{
	Super::BeginPlay();
	UpdateButton();
	if (AShiftManager* Manager = AShiftManager::GetShiftManager(this))
	{
		Manager->OnPowerOut.AddDynamic(this, &ASafeDoor::HandlePowerOut);
	}
}

bool ASafeDoor::CanInteract_Implementation(const AActor* Interactor) const
{
	const AShiftManager* Manager = AShiftManager::GetShiftManager(this);
	return Interactor && FVector::Dist2D(GetActorLocation(), Interactor->GetActorLocation()) <= UseDistance && !(Manager && Manager->bPowerOut);
}

void ASafeDoor::Interact_Implementation(AActor* Interactor)
{
	if (CanInteract_Implementation(Interactor))
	{
		SetClosed(!bClosed);
	}
}

void ASafeDoor::HandlePowerOut()
{
	SetClosed(false);
	SurfaceGlow::Set(this, TEXT("LightStatus"), 0.f);
}

void ASafeDoor::SetClosed(bool bNewClosed)
{
	if (bClosed == bNewClosed)
	{
		return;
	}
	bClosed = bNewClosed;
	UpdateButton();
	UGameplayStatics::PlaySoundAtLocation(this, MoveSound, GetActorLocation());
	SetActorTickEnabled(true);
}

void ASafeDoor::UpdateButton()
{
	const FLinearColor Open(0.1f, 1.f, 0.2f), Closed(1.f, 0.05f, 0.02f);
	SurfaceGlow::Set(this, TEXT("LightStatus"), 3.f, bClosed ? &Closed : &Open);
}

bool ASafeDoor::IsBlocked() const
{
	TArray<AActor*> Inside;
	Doorway->GetOverlappingActors(Inside, APawn::StaticClass());
	return Inside.Num() > 0;
}

bool ASafeDoor::IsInAnyDoorway(const AActor* Actor)
{
	for (TActorIterator<ASafeDoor> It(Actor->GetWorld()); It; ++It)
	{
		// A little wider than the box itself: the wall is 26 cm thick and a body sticks out.
		const FVector Local = It->GetActorTransform().InverseTransformPosition(Actor->GetActorLocation());
		if (FMath::Abs(Local.X) < 90.f && FMath::Abs(Local.Y) < 90.f)
		{
			return true;
		}
	}
	return false;
}

void ASafeDoor::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (bClosed && IsBlocked())
	{
		return; // Wait. It goes on by itself when the doorway is free.
	}
	Shut = FMath::FInterpConstantTo(Shut, bClosed ? 1.f : 0.f, DeltaTime, 1.f / MoveTime);
	Slab->SetRelativeLocation(FVector(0.f, 0.f, OpenHeight * (1.f - Shut)));
	if (Shut == (bClosed ? 1.f : 0.f))
	{
		SetActorTickEnabled(false);
	}
}
