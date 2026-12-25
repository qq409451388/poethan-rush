#pragma once
#include <cmath>

// Metres. X runs along the straights, Y runs to the driver's right at spawn.
namespace RushGround
{
    constexpr double LimitX=1750, LimitY=760;
    constexpr double StraightY=-660, StartX=-1500, FinishX=1500;
    constexpr double Tangent=960, Radius=550, LaneHalf=12;
    constexpr double BumpX=580, BumpY=230, BumpSpacing=9, BumpWidth=1.8;
    constexpr int BumpCount=12;

    struct Station { double X,Y; const char* Name; };
    constexpr Station Stations[]={
        {0,0,"自由广场"}, {StartX,StraightY,"直线加速"}, {-Tangent,-Radius,"高速环线"},
        {-415,-330,"绕桩"}, {-200,40,"定圆"}, {220,170,"八字"},
        {-435,370,"连续 S 弯"}, {490,BumpY,"悬挂测试"}, {590,-215,"发卡弯"}
    };
    constexpr int StationCount=sizeof(Stations)/sizeof(Stations[0]);

    inline double LoopOffset(double x,double y)
    {
        const double end=std::abs(x)-Tangent;
        return (end>0 ? std::hypot(end,y) : std::abs(y))-Radius;
    }
    inline double Bump(double x,double y)
    {
        if(std::abs(y-BumpY)>5 || x<BumpX || x>=BumpX+BumpCount*BumpSpacing)return 0;
        const double d=std::fmod(x-BumpX,BumpSpacing);
        return d<BumpWidth ? .035*(1-std::cos(6.283185307179586*d/BumpWidth)) : 0.;
    }

    constexpr int Sprint=1;
    constexpr double TimingLine=StartX+400.;
    constexpr double StripHalf=11.;

    // Times are first crossings, interpolated between 120 Hz samples.
    // Keep the result on screen until reset, including after braking.
    struct SprintRun
    {
        double Time=0,To100=0,To200=0,To400m=0,TrapKmh=0;
        bool Invalid=false,Boosted=false,TimingFault=false;
        bool Complete() const { return To400m>0 && To200>0; }
        double From100() const { return To200>0 ? To200-To100 : 0; }

        void Interrupt()
        {
            if(!Invalid&&Time>0&&!Complete())TimingFault=Invalid=true;
        }
        void Tick(double dt,double oldX,double x,double y,double oldSpeed,double speed,bool boost)
        {
            if(Invalid || Complete())return;
            if(x<oldX || std::abs(y-StraightY)>StripHalf || x>FinishX){
                Invalid=true;
                return;
            }
            if(Time==0 && speed==0)return;
            Boosted|=boost;
            auto Cross=[&](double target,double& split){
                if(split==0 && oldSpeed<target && speed>=target)
                    split=Time+dt*(target-oldSpeed)/(speed-oldSpeed);
            };
            Cross(100./3.6,To100);
            Cross(200./3.6,To200);
            if(To400m==0 && oldX<TimingLine && x>=TimingLine){
                const double t=(TimingLine-oldX)/(x-oldX);
                To400m=Time+t*dt;
                TrapKmh=(oldSpeed+(speed-oldSpeed)*t)*3.6;
            }
            Time+=dt;
        }
    };
}
