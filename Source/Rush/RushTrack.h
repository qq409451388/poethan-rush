#pragma once

#include "CoreMinimal.h"

class AActor;

// Distances in metres, world coordinates in cm. S increases towards the finish.
class FRushTrack
{
public:
    FRushTrack();
    int32 Id=1;
    void Select(int32 Course);
    void Build(AActor* Owner);
    FVector At(double S, double Side = 0.) const;
    double Heading(double S) const;
    double Curve(double S) const;
    double Length() const { return Id==0?16000.:Id==1?12000.:Id==2?9600.:10500.; }
    double Half() const { return Id==2?5.8:9.; }
    double Grade(double S) const;
    double Elevation(double S) const;
    double Practice() const { return Id==0?7610.:Id==1?3800.:Id==2?940.:4125.; }

private:
    TArray<FVector2D> Centre;
    TArray<double> Angles;
};
