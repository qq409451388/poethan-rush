#pragma once
#include <algorithm>
#include <cmath>

// Units: kg, metres, seconds. Front shares are fractions of total load/torque.
struct FVehicleConfig {
    int tune=2, drive=1, aid=1, suspension=1;
    bool large=false, absOn=true;
    double mass=1800., wheelbase=2.857, height=.51, inertia=2920.;
    struct Profile {
        double rack,grip,differential,brakeFront,stability,angle,charge,consumption,gripGain;
    };
    static constexpr Profile presets[]={
        {1.07,1.12,.29,.66,1.,0.,1.04,.98,1.6},
        {1.04,1.06,.38,.64,.88,.24,1.08,1.,1.33},
        {1.,1.,.57,.61,.69,.67,1.,1.,1.},
        {1.08,.97,.74,.59,.51,.83,1.22,1.08,.78},
        {1.13,.94,.91,.56,.32,1.02,1.42,1.13,.55}
    };
    const Profile& Tune()const{return presets[std::clamp(tune,0,4)];}
    double FrontLoad()const{return drive==0?.61:drive==1?.52:.55;}
    double FrontTorque()const{return drive==0?1.:drive==1?0.:drive==2?.4:.58;}
    int Key()const{return (((((tune*4+drive)*3+aid)*3+suspension)*2+int(large))*2+int(absOn));}
    static FVehicleConfig Decode(int key){
        FVehicleConfig v;
        if(key<0||key>=720)return v;
        v.absOn=key%2; key/=2;v.large=key%2;key/=2;
        v.suspension=key%3;key/=3;v.aid=key%3;key/=3;v.drive=key%4;v.tune=key/4;
        return v;
    }
};

struct FDrivingAssist {
    double traction,stability,counter,guide;
    static FDrivingAssist For(int index){
        if(index==0)return {1.,1.,1.,1.};
        if(index==1)return {.46,.48,.45,.55};
        return {0.,0.,0.,0.};
    }
};

struct FAxleGrip {
    double frontLoad=.52,front=1.,rear=1.,push=0.,loose=0.,traction=1.;
    void Solve(const FVehicleConfig& v,double longitudinal,double lateral,double demand,
               double thrust,bool brake,bool handbrake,double grip){
        const auto& p=v.Tune();
        const auto aid=FDrivingAssist::For(v.aid);
        const double staticFront=v.FrontLoad();
        frontLoad=std::clamp(staticFront-longitudinal*v.height/(9.81*v.wheelbase),.23,.8);
        const double rollLoss=std::min(.16,std::abs(lateral)*.005*(1.18-v.suspension*.16));
        const double mu=grip*p.grip*(1.-rollLoss);
        const double fraction=brake?p.brakeFront:v.FrontTorque();
        auto usage=[&](double share,double load){
            return std::abs(thrust)*share/(load*mu*15.8);
        };
        double f=usage(fraction,frontLoad),r=usage(1.-fraction,1.-frontLoad);
        const double peak=std::max(f,r);
        traction=brake?1.:1.-aid.traction*std::clamp(peak-.94,0.,.45);
        auto capacity=[&](double use){
            const double lock=brake&&v.absOn?std::min(.86,use):use*traction;
            return std::sqrt(std::max(.044,1.-lock*lock));
        };
        front=mu*capacity(f)*frontLoad/staticFront;
        rear=mu*capacity(r)*(1.-frontLoad)/(1.-staticFront)*(handbrake?.24:1.);
        const double stress=std::clamp(std::abs(demand)/13.,0.,1.);
        push=stress*std::clamp(1.-front+.24*(rear-front),0.,.88);
        loose=stress*std::clamp(1.-rear+.23*(front-rear)+.17*p.differential*r,0.,1.);
    }
};
