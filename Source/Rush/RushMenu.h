#pragma once

#include "CoreMinimal.h"
#include "VehicleConfig.h"

// The same rectangles are used by Canvas and mouse hit testing, including
// non-16:9 viewports and Retina back buffers.
struct FRushMenu
{
    enum EAction { None=-1, Course0=0, Start=5, Help, Settings, Quit, Back,
                   Balanced, Standard, High, Extreme, Apply, Resume, Reset, Practice, SheetQuit, Garage, Tune, Drive, Aid, Spring, Bottle, Abs, Ghost };
    static FBox2D Bounds(int32 Action,float W,float H)
    {
        auto Rect=[](float X,float Y,float A,float B){
            return FBox2D(FVector2D(X,Y),FVector2D(X+A,Y+B));
        };
        const float L=W*.5f-412,Y=H*.5f-364;
        if(Action>=0&&Action<Start)return Rect(95,H-510+68*Action,514,62);
        if(Action>=Balanced&&Action<=Extreme)return Rect(L+54,Y+171+92*(Action-Balanced),716,80);
        if(Action>=Tune&&Action<=Ghost)return Rect(W*.5f-550,H*.5f-226+66*(Action-Tune),524,58);
        switch(Action){
            case Garage:return Rect(626,H-144,190,66);
            case Start:return Rect(95,H-144,273,66);
            case Settings:return Rect(388,H-144,218,66);
            case Help:return Rect(95,H-70,160,52);
            case Quit:return Rect(482,H-70,124,52);
            case Practice:return Rect(259,H-70,218,52);
            case Back:return Rect(L+48,Y+630,248,68);
            case Apply:return Rect(L+513,Y+630,257,68);
            case Resume:return Rect(L+44,Y+624,287,70);
            case Reset:return Rect(L+354,Y+624,223,70);
            default:return Rect(L+600,Y+624,192,70);
        }
    }
    int32 Active=Standard, Saved=Standard, Pending=Standard, Hover=None;
    bool Open=false, WriteError=false, InGarage=false, DraftGhost=true;
    FVehicleConfig Draft;
    void Cycle(int32 Action);
    void LoadTuning(FVehicleConfig& Vehicle,bool& Show);
    bool SaveTuning();
    void Load();
    void Save();
    static const TCHAR* Title(int32 Tier);
};
