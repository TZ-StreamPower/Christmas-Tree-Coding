#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WinterPostTreeLights.generated.h"

class UInstancedStaticMeshComponent;
class UPointLightComponent;
class UStaticMesh;
class UMaterialInterface;

/**
 * The 288 tree bulbs from whitebox/index.html, rebuilt as one instanced component
 * plus the warm halo light. Same spiral formula and dimensions, converted to centimetres.
 * Replaces the static TreeLights group in WinterPost_Street.glb once placed (delete that folder).
 */
UCLASS()
class WINTERPOST_API AWinterPostTreeLights : public AActor
{
	GENERATED_BODY()

public:
	AWinterPostTreeLights();

	UFUNCTION(BlueprintCallable, Category = "Winter Post")
	void SetLit(bool bInLit);

	UFUNCTION(BlueprintCallable, Category = "Winter Post")
	void ToggleLit() { SetLit(!bLit); }

	UFUNCTION(BlueprintPure, Category = "Winter Post")
	bool IsLit() const { return bLit; }

	/** Halo intensity per preset, in candela. Night is brightest, as on the web. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Winter Post")
	float HaloIntensity = 60.f;

	virtual void OnConstruction(const FTransform& Transform) override;

protected:
	UPROPERTY(VisibleAnywhere, Category = "Winter Post")
	TObjectPtr<UInstancedStaticMeshComponent> Bulbs;

	UPROPERTY(VisibleAnywhere, Category = "Winter Post")
	TObjectPtr<UPointLightComponent> Halo;

	/** Small sphere mesh. Defaults to the engine sphere, scaled to the web bulb radius (4.3 cm). */
	UPROPERTY(EditAnywhere, Category = "Winter Post")
	TObjectPtr<UStaticMesh> BulbMesh;

	/** Emissive material for the bulbs, colour 0xffde90 in the web build. */
	UPROPERTY(EditAnywhere, Category = "Winter Post")
	TObjectPtr<UMaterialInterface> BulbMaterial;

	UPROPERTY(EditAnywhere, Category = "Winter Post")
	int32 BulbCount = 288;

	UPROPERTY(EditAnywhere, Category = "Winter Post")
	bool bLit = true;

private:
	void BuildBulbs();
};
