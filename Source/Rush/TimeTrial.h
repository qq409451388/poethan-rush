#pragma once
#include "RaceSession.h"
#include "M4Dynamics.h"
#include <vector>
#include <cstring>
#include <cstdint>

struct FGhostPose {
    double time,s,side,yaw,pitch,roll,heave,travel,steer;
    bool Valid(double length)const{
        return time>=0&&time<=3600&&s>=0&&s<=length&&std::abs(side)<=10&&
            std::abs(yaw)<10000&&std::abs(pitch)<2&&std::abs(roll)<2&&
            std::abs(heave)<1&&std::abs(travel)<400000&&std::abs(steer)<=31.;
    }
};

struct FTimeTrial {
    static constexpr int Stride=4;
    static constexpr size_t Limit=108002;
    std::vector<FGhostPose> best,run;
    bool improved=false,writeError=false;
    double Best()const{return best.empty()?0.:best.back().time;}
    void Start(){run.clear();best.clear();improved=writeError=false;}
    void Record(double t,double s,double side,const FM4Dynamics& c,bool finish=false){
        if(run.size()>=Limit||(!finish&&!run.empty()&&t-run.back().time<Stride*FRaceSession::Step-1.e-9))return;
        run.push_back({t,s,side,c.yaw,c.pitch,c.roll,c.heave,c.travel,c.FrontWheelDegrees()});
    }
    static bool Complete(const std::vector<FGhostPose>& poses,double length){
        if(poses.size()<2||poses.size()>Limit||poses.front().time!=0||poses.front().s!=0||poses.back().s!=length)return false;
        double prev=-.001;
        for(auto& f:poses){
            if(!f.Valid(length)||f.time<=prev||f.time-prev>Stride*FRaceSession::Step+1.e-6)return false;
            prev=f.time;
        }
        return true;
    }
    bool Candidate(const FRaceSession& race,bool done,bool test,double length)const{
        return !test&&race.CanRecord(done)&&(!Best()||race.Elapsed<Best())&&
            Complete(run,length)&&run.back().time==race.Elapsed;
    }
    // The file is local to this release, route and configuration. Bound and
    // validate every pose before it may affect a render transform.
    bool Read(const void* bytes,size_t size,double length){
        if(!size||size%sizeof(FGhostPose)||size/sizeof(FGhostPose)>Limit)return false;
        std::vector<FGhostPose> tmp(size/sizeof(FGhostPose));
        std::memcpy(tmp.data(),bytes,size);
        if(!Complete(tmp,length))return false;
        best.swap(tmp);
        return true;
    }
    FGhostPose At(double t)const{
        auto it=std::lower_bound(best.begin(),best.end(),t,[](const FGhostPose& f,double v){return f.time<v;});
        if(it==best.end())return best.back();
        if(it==best.begin())return *it;
        const auto& a=*(it-1);const auto& b=*it;
        const double q=(t-a.time)/(b.time-a.time);
        auto mix=[q](double x,double y){return x+(y-x)*q;};
        return {t,mix(a.s,b.s),mix(a.side,b.side),a.yaw+std::remainder(b.yaw-a.yaw,6.283185307179586)*q,
            mix(a.pitch,b.pitch),mix(a.roll,b.roll),mix(a.heave,b.heave),mix(a.travel,b.travel),mix(a.steer,b.steer)};
    }
};
