#pragma once
#include "M4Dynamics.h"
#include "TrainingGround.h"
#include <algorithm>

// Shared by the game and the windowless tests. S/side are world X/Y in
// training, or distance along the road and signed offset in a time trial.
inline void AdvanceRushCar(const FRushTrack& track, FM4Dynamics& car, double& s, double& side,
                           double& hit, double dt, double turn, bool gas, bool brake,
                           bool shift, bool boost)
{
    car.Pedals(dt,gas,brake);
    const bool yard=track.IsTraining();
    const double axis=track.Heading(s), k=track.Curve(s);
    const double radius=std::clamp(1.-k*side,.75,1.25);
    const double slope=std::atan(track.Grade(s)/radius);
    auto axle=[&](double distance){
        return yard ? RushGround::Bump(s+distance*std::cos(car.yaw),side+distance*std::sin(car.yaw)) : 0.;
    };
    const double grade=slope*std::cos(car.heading-axis)*(car.reverse?-1.:1.);
    car.Step(dt,turn,gas,brake,shift,boost,axis,k/radius,grade,yard,axle(1.43),axle(-1.43));
    const double relative=car.heading-axis;
    const double step=car.SignedSpeed()*dt;
    s+=step*std::cos(relative)*std::cos(slope)/radius;
    side+=step*std::sin(relative);
    hit=std::max(0.,hit-dt);

    const double border=track.Half()-1.1-1.03*std::abs(std::sin(car.yaw-axis));
    const double left=yard ? -RushGround::LimitX+2.5 : 0.;
    const double right=yard ? RushGround::LimitX-2.5 : track.Length();
    const double width=yard ? RushGround::LimitY-2.5 : border;
    const bool endWall=s<left || (yard && s>right);
    s=std::clamp(s,left,right);
    if(endWall || std::abs(side)>width){
        side=std::clamp(side,-width,width);
        if(yard || endWall || car.speed<10.){
            // Keep the player's orientation so they can back off the barrier.
            car.speed=0;
        }else{
            // Deflect a glancing hit along the nearer tangent, even going upstream.
            const double tangent=car.heading-std::remainder(relative,3.141592653589793);
            const double sign=side>0 ? 1. : -1.;
            side=sign*(width-.03);
            if(hit<=0.)car.speed*=1.-std::clamp(.064+std::abs(car.heading-tangent)*.86,.065,.32);
            car.speed=std::max(0.,car.speed-dt*13.);
            car.heading=tangent-sign*(std::cos(relative)>0?.05:-.05);
        }
        if(hit<=0.)hit=.43;
        car.WallContact();
    }
}
