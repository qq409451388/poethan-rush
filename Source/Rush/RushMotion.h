#pragma once
#include "M4Dynamics.h"
#include "TrainingGround.h"
#include <algorithm>

// Shared by the game and the windowless tests. S/side are world X/Y in
// training, or distance along the road and signed offset in a time trial.
// Return the unclamped station for sub-step finish timing.
inline double AdvanceRushCar(const FRushTrack& track, FM4Dynamics& car, double& s, double& side,
                           double& hit, double dt, double turn, bool gas, bool brake,
                           bool shift, bool boost, bool hand=false)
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
    const auto previous=static_cast<const FNitroSystem&>(car);
    double guideAxis=axis,guideCurve=k/radius,guideOffset=side;
    const bool loop=yard&&std::abs(RushGround::LoopOffset(s,side))<=RushGround::LaneHalf;
    if(loop){
        const double end=s-std::clamp(s,-RushGround::Tangent,RushGround::Tangent);
        guideAxis=std::atan2(end,-side);
        guideCurve=end!=0?1./RushGround::Radius:0.;
        if(std::cos(car.heading-guideAxis)<0){guideAxis+=3.141592653589793;guideCurve=-guideCurve;}
        guideOffset=RushGround::LoopOffset(s,side);
    }
    const bool pad=yard&&!loop&&std::abs(side-RushGround::StraightY)>RushGround::StripHalf;
    car.Step(dt,turn,gas,brake,shift,boost,guideAxis,guideCurve,grade,pad,
             axle(car.wheelbase*.5),axle(-car.wheelbase*.5),hand,guideOffset);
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
    const double reached=s;
    s=std::clamp(s,left,right);
    if(endWall || std::abs(side)>width){
        // A collision invalidates this step's rewards but still costs any
        // fuel used to start or maintain a boost.
        static_cast<FNitroSystem&>(car)=previous;
        car.Begin(dt,boost,car.reverse||brake||car.wipeout>0,car);
        // Roll back the launch kick before applying the impact loss.
        car.speed=std::max(0.,car.speed-car.miniImpulse);
        car.miniImpulse=0.;
        const double normal=endWall?1.:std::abs(std::sin(relative));
        const auto impact=normal<.18?FM4Dynamics::Brush:normal<.69?FM4Dynamics::SideHit:FM4Dynamics::HeadOn;
        side=std::clamp(side,-width,width);
        if(yard || endWall || car.speed<10.){
            // Keep the player's orientation so they can back off the barrier.
            car.speed=0;
        }else{
            // Deflect a glancing hit along the nearer tangent, even going upstream.
            const double tangent=car.heading-std::remainder(relative,3.141592653589793);
            const double sign=side>0 ? 1. : -1.;
            side=sign*(width-.03);
            if(hit<=0.||impact>car.impact){
                const double loss=impact==FM4Dynamics::Brush?.07+.38*normal:
                    impact==FM4Dynamics::SideHit?.16+.42*normal:.49+.26*normal;
                car.speed*=1.-loss;
            }
            car.speed=std::max(0.,car.speed-dt*13.);
            car.heading=tangent-sign*(std::cos(relative)>0?.05:-.05);
        }
        if(hit<=0.)hit=.43;
        car.WallContact(impact);
    }
    return reached;
}
