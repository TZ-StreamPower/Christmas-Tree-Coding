#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WinterPostLightingDirector.generated.h"

class ADirectionalLight;
class ASkyLight;
class AExponentialHeightFog;
class APointLight;
class AWinterPostTreeLights;

/**
 * Runtime day / dusk / night switch, the in-engine version of the web 时段 selector.
 * Reads Content/WinterPost/Data/lighting-presets.json, written by ue5/export/export-gltf.cjs,
 * so both builds share one source of truth for colours and sun directions.
 */
UCLASS()
class WINTERPOST_API AWinterPostLightingDirector : public AActor
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, CallInEditor, Category = "Winter Post")
	void ApplyDay() { ApplyPreset(TEXT("day")); }

	UFUNCTION(BlueprintCallable, CallInEditor, Category = "Winter Post")
	void ApplyDusk() { ApplyPreset(TEXT("dusk")); }

	UFUNCTION(BlueprintCallable, CallInEditor, Category = "Winter Post")
	void ApplyNight() { ApplyPreset(TEXT("night")); }

	/** Returns false and logs if the preset file or entry is missing. */
	UFUNCTION(BlueprintCallable, Category = "Winter Post")
	bool ApplyPreset(const FString& Name);

	UPROPERTY(EditInstanceOnly, Category = "Winter Post")
	TObjectPtr<ADirectionalLight> Sun;

	UPROPERTY(EditInstanceOnly, Category = "Winter Post")
	TObjectPtr<ASkyLight> Sky;

	UPROPERTY(EditInstanceOnly, Category = "Winter Post")
	TObjectPtr<AExponentialHeightFog> Fog;

	UPROPERTY(EditInstanceOnly, Category = "Winter Post")
	TArray<TObjectPtr<APointLight>> StreetLamps;

	UPROPERTY(EditInstanceOnly, Category = "Winter Post")
	TObjectPtr<AWinterPostTreeLights> Tree;

	/** Physical sun illuminance (lux) per preset. The web values are relative weights. */
	UPROPERTY(EditAnywhere, Category = "Winter Post")
	TMap<FString, float> SunLux = {{TEXT("day"), 10.f}, {TEXT("dusk"), 4.f}, {TEXT("night"), 0.4f}};

	/** Street lamp intensity (candela) at full pavement spill. */
	UPROPERTY(EditAnywhere, Category = "Winter Post")
	float LampCandela = 2000.f;
};
