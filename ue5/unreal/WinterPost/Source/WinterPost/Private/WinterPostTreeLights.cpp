#include "WinterPostTreeLights.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	// glTF (x, y, z) in metres, Y up  ->  Unreal (z, x, y) in centimetres, Z up.
	FVector FromWeb(double X, double Y, double Z) { return FVector(Z, X, Y) * 100.0; }
}

AWinterPostTreeLights::AWinterPostTreeLights()
{
	PrimaryActorTick.bCanEverTick = false;

	Bulbs = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Bulbs"));
	SetRootComponent(Bulbs);
	Bulbs->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Bulbs->SetCastShadow(false);

	Halo = CreateDefaultSubobject<UPointLightComponent>(TEXT("Halo"));
	Halo->SetupAttachment(Bulbs);
	// whitebox/index.html: PointLight(0xffc377, 0, 7, 1.25) at (.18, 3.85, 2.72).
	Halo->SetRelativeLocation(FromWeb(0.18, 3.85, 2.72));
	Halo->SetLightColor(FLinearColor::FromSRGBColor(FColor(0xff, 0xc3, 0x77)));
	Halo->SetAttenuationRadius(700.f);
	Halo->SetSourceRadius(40.f);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (Sphere.Succeeded())
	{
		BulbMesh = Sphere.Object;
	}
}

void AWinterPostTreeLights::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BuildBulbs();
	SetLit(bLit);
}

void AWinterPostTreeLights::BuildBulbs()
{
	Bulbs->ClearInstances();
	Bulbs->SetStaticMesh(BulbMesh);
	if (BulbMaterial)
	{
		Bulbs->SetMaterial(0, BulbMaterial);
	}
	// Engine sphere is 100 cm across. Web bulbs have radius 0.043 m.
	const FVector Scale(0.086);
	for (int32 I = 0; I < BulbCount; ++I)
	{
		const double V = double(I) / BulbCount;
		const double A = V * PI * 18.0;
		const double R = 2.32 * FMath::Pow(1.0 - V, 0.78) + 0.095;
		Bulbs->AddInstance(FTransform(FQuat::Identity, FromWeb(R * FMath::Cos(A), 1.56 + V * 6.69, R * FMath::Sin(A)), Scale));
	}
}

void AWinterPostTreeLights::SetLit(bool bInLit)
{
	bLit = bInLit;
	Bulbs->SetVisibility(bLit);
	Halo->SetIntensity(bLit ? HaloIntensity : 0.f);
}
