// Third Shift

#include "ShiftLight.h"
#include "Components/AudioComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "SurfaceGlow.h"
#include "TimerManager.h"

AShiftLight::AShiftLight()
{
	PrimaryActorTick.bCanEverTick = false;
	Tags.Add(TEXT("ShiftLight"));

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	SetRootComponent(Mesh);
	Mesh->SetCollisionProfileName(TEXT("NoCollision"));
	Mesh->SetCastShadow(false); // Or the lamp would block its own light.

	Light = CreateDefaultSubobject<URectLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Mesh);
	Light->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -8.f), FRotator(-90.f, 0.f, 0.f)); // Shine down.
	Light->SourceWidth = 110.f;
	Light->SourceHeight = 50.f;
	Light->AttenuationRadius = 900.f;
	Light->SetLightColor(FLinearColor(0.80f, 1.f, 0.86f));

	Hum = CreateDefaultSubobject<UAudioComponent>(TEXT("Hum"));
	Hum->SetupAttachment(Mesh);
	Hum->SetAutoActivate(false); // SetPowered starts it.
}

void AShiftLight::BeginPlay()
{
	Super::BeginPlay();
	SetPowered(bPowered && !bEmergency);
}

void AShiftLight::SetPowered(bool bNewPowered)
{
	bPowered = bNewPowered;
	Show(bPowered);
	UpdateHum();
	GetWorldTimerManager().ClearTimer(FlickerTimer);
	if (bPowered && bFlickers)
	{
		FlashesLeft = 0;
		FlickerStep();
	}
}

void AShiftLight::SetActorHiddenInGame(bool bNewHidden)
{
	Super::SetActorHiddenInGame(bNewHidden);
	UpdateHum();
}

void AShiftLight::UpdateHum()
{
	const bool bShouldHum = bPowered && !IsHidden() && HasActorBegunPlay();
	if (!bShouldHum)
	{
		Hum->Stop();
	}
	else if (!Hum->IsPlaying())
	{
		Hum->Play(FMath::FRandRange(0.f, 3.f)); // Each lamp starts at another point, or they sound like one.
	}
}

void AShiftLight::Show(bool bOn)
{
	bLit = bOn;
	Light->SetVisibility(bOn);
	SurfaceGlow::Set(this, TEXT("LightWhite"), bOn ? LampGlow : 0.f);
}

void AShiftLight::FlickerStep()
{
	float Wait = 0.f;
	if (FlashesLeft > 0)
	{
		Show(!bLit);
		--FlashesLeft;
		Wait = FMath::FRandRange(0.03f, 0.12f);
	}
	else
	{
		Show(true);
		FlashesLeft = 2 * FMath::RandRange(1, 4); // An even number, so it ends with the light on.
		Wait = FMath::FRandRange(FlickerPauseMin, FMath::Max(FlickerPauseMin, FlickerPauseMax));
	}
	GetWorldTimerManager().SetTimer(FlickerTimer, this, &AShiftLight::FlickerStep, Wait, false);
}
