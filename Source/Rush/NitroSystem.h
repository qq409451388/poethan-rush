#pragma once
#include "VehicleConfig.h"

// Fuel is in short-bottle equivalents. The timer is in remaining seconds.
// While drifting and boosting, a completed new bottle waits for release of
// the slide. It never spends the player's existing inventory.
struct FNitroSystem {
    static constexpr int NitroCapacity=3;
    static constexpr double NitroDuration=2.5;
    double fuel=.55,nitro=0,pending=0,extended=0,flow=0;
    int NitroCharges()const{return int(fuel);}
    double NitroFraction()const{return fuel-NitroCharges();}
    double Duration(const FVehicleConfig& v)const{return NitroDuration/v.Tune().consumption;}
    bool boostingKey=false;
    void Begin(double dt,bool key,bool inhibit,const FVehicleConfig& v){
        const bool tap=key&&!boostingKey;
        boostingKey=key;
        const double duration=Duration(v);
        flow=1.;
        if(v.large){
            nitro=0.;
            if(key&&!inhibit&&fuel>0.){
                // Only the energy actually present may power this step.
                flow=std::min(1.,fuel*duration/dt);
                fuel=std::max(0.,fuel-dt/duration);
                nitro=std::max(dt,fuel*duration);
            }
            return;
        }
        nitro=std::max(0.,nitro-dt);
        if(nitro<1e-9)nitro=0.;
        if(tap&&!inhibit&&nitro==0&&fuel>=1.){
            fuel-=1.;nitro=duration;extended=0.;
        }
    }
    void Collect(double units,bool sliding,const FVehicleConfig& v){
        if(units<=0)return;
        units*=v.Tune().charge;
        if(v.large||nitro<=0){
            fuel=std::min(NitroCapacity-pending,fuel+units);
            return;
        }
        const double duration=Duration(v);
        const double held=std::min(units*.44,std::max(0.,3.-fuel-pending));
        const double extra=std::min((units-held)*duration,std::max(0.,duration-nitro));
        nitro+=extra;extended+=extra;
        const double store=std::min(units-extra/duration,std::max(0.,3.-fuel-pending));
        if(sliding)pending+=store;
        else fuel=std::min(3.,fuel+store);
    }
    void Settle(){fuel=std::min(3.,fuel+pending);pending=0.;}
};
