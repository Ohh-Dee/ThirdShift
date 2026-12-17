// Third Shift

#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "SecurityInteractable.generated.h"

UINTERFACE(BlueprintType)
class THIRDSHIFT_API USecurityInteractable : public UInterface
{
	GENERATED_BODY()
};

/**
 * Anything the guard can use with E: a desk, a panel, a door.
 *
 * An interface is a promise: "I have these functions". The guard can then use any object that
 * makes the promise, without knowing what kind of object it is.
 * In C++, call these through ISecurityInteractable::Execute_Interact(Object, Interactor), because
 * that also works when a Blueprint implements them.
 */
class THIRDSHIFT_API ISecurityInteractable
{
	GENERATED_BODY()

public:
	/** E was pressed while looking at this. */
	UFUNCTION(BlueprintCallable, BlueprintNativeEvent, Category = "ThirdShift|Interact")
	void Interact(AActor* Interactor);

	/** E was released. Only matters for things you have to hold. */
	UFUNCTION(BlueprintCallable, BlueprintNativeEvent, Category = "ThirdShift|Interact")
	void StopInteract(AActor* Interactor);

	/** Whether using this does something right now. */
	UFUNCTION(BlueprintCallable, BlueprintNativeEvent, Category = "ThirdShift|Interact")
	bool CanInteract(const AActor* Interactor) const;
};
