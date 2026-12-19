#include "WinterPostLightingDirector.h"

#include "WinterPostTreeLights.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PointLight.h"
#include "Engine/SkyLight.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogWinterPost, Log, All);

namespace
{
	FVector ReadVector(const TSharedPtr<FJsonObject>& Obj, const FString& Field)
	{
		const TArray<TSharedPtr<FJsonValue>>* Values = nullptr;
		if (!Obj.IsValid() || !Obj->TryGetArrayField(Field, Values) || Values->Num() < 3)
		{
			return FVector::ZeroVector;
		}
		return FVector((*Values)[0]->AsNumber(), (*Values)[1]->AsNumber(), (*Values)[2]->AsNumber());
	}

	FLinearColor ReadColor(const TSharedPtr<FJsonObject>& Obj, const FString& Field)
	{
		const FVector V = ReadVector(Obj, Field);
		return FLinearColor(V.X, V.Y, V.Z);
	}
}

bool AWinterPostLightingDirector::ApplyPreset(const FString& Name)
{
	const FString File = FPaths::ProjectContentDir() / TEXT("WinterPost/Data/lighting-presets.json");
	FString Text;
	TSharedPtr<FJsonObject> Root;
	if (!FFileHelper::LoadFileToString(Text, *File) ||
		!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid())
	{
		UE_LOG(LogWinterPost, Warning, TEXT("Cannot read %s"), *File);
		return false;
	}
	const TSharedPtr<FJsonObject>* PresetPtr = nullptr;
	if (!Root->TryGetObjectField(Name, PresetPtr))
	{
		UE_LOG(LogWinterPost, Warning, TEXT("No preset '%s' in %s"), *Name, *File);
		return false;
	}
	const TSharedPtr<FJsonObject>& P = *PresetPtr;

	if (Sun)
	{
		const TSharedPtr<FJsonObject> SunObj = P->GetObjectField(TEXT("sun"));
		const FVector Web = ReadVector(SunObj, TEXT("direction"));
		const FVector TowardLight(Web.Z, Web.X, Web.Y);
		Sun->SetActorRotation((-TowardLight).Rotation());
		UDirectionalLightComponent* Light = CastChecked<UDirectionalLightComponent>(Sun->GetLightComponent());
		Light->SetLightColor(ReadColor(SunObj, TEXT("color")));
		Light->SetIntensity(SunLux.FindRef(Name));
	}
	if (Sky)
	{
		const TSharedPtr<FJsonObject> Hemi = P->GetObjectField(TEXT("hemisphere"));
		USkyLightComponent* Light = Sky->GetLightComponent();
		Light->SetLightColor(ReadColor(Hemi, TEXT("sky")));
		Light->SetIntensity(Hemi->GetNumberField(TEXT("intensity")) * 0.5f);
	}
	if (Fog)
	{
		const TSharedPtr<FJsonObject> FogObj = P->GetObjectField(TEXT("fog"));
		Fog->GetComponent()->SetFogInscatteringColor(ReadColor(FogObj, TEXT("color")));
	}
	const float Spill = P->GetNumberField(TEXT("pavementSpill"));
	for (APointLight* Lamp : StreetLamps)
	{
		if (Lamp)
		{
			Lamp->PointLightComponent->SetIntensity(Spill * LampCandela);
		}
	}
	if (Tree)
	{
		const TSharedPtr<FJsonObject> Halo = P->GetObjectField(TEXT("treeHalo"));
		Tree->HaloIntensity = Halo->GetNumberField(TEXT("intensity")) * 40.f;
		Tree->SetLit(Tree->IsLit());
	}
	UE_LOG(LogWinterPost, Log, TEXT("Applied lighting preset %s"), *Name);
	return true;
}
