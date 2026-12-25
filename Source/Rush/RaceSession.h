#pragma once
#include <algorithm>
#include <cmath>

// Times are monotonic seconds in one clock domain, not dilated world time.
struct FRaceSession
{
    static constexpr double Step=1./120., MaxFrame=.12;
    double Last=-1, Remainder=0, Elapsed=0, Lost=0, Worst=0;
    int SlowFrames=0, Truncated=0;
    bool Practice=false;
    bool Eligible()const{return !Practice && Truncated==0;}
    bool CanRecord(bool Finished)const{return Finished&&Elapsed>0&&Eligible();}

    void Suspend(){Last=-1;}
    void Frame(double Now,bool Timing=true)
    {
        const double Delta=Last<0?0.:Now-Last;
        Last=Now;
        if(!std::isfinite(Delta)||Delta<0){
            ++Truncated;
            Last=-1;
            return;
        }
        // Keep physics responsive even before the start and after the strip.
        // Only lost time during a measured interval disqualifies a run.
        Remainder+=std::min(Delta,MaxFrame);
        if(!Timing)return;
        Worst=std::max(Worst,Delta);
        if(Delta>1./30.+1e-8)++SlowFrames;
        if(Delta>MaxFrame+1e-8){
            ++Truncated;
            Lost+=Delta-MaxFrame;
        }
    }
    bool Next(double& Boundary)
    {
        if(Remainder+1e-9<Step)return false;
        Remainder=std::max(0.,Remainder-Step);
        Boundary=Last-Remainder;
        return true;
    }
    void Tick(bool Moving,double FinishFraction=1.)
    {
        if(Moving||Elapsed>0)Elapsed+=Step*std::clamp(FinishFraction,0.,1.);
    }
    static double Crossing(double Before,double After,double Line)
    {
        return After>Before?std::clamp((Line-Before)/(After-Before),0.,1.):1.;
    }
};
