#include "TrackMath.h"
#include "RushMotion.h"
#include <cassert>
#include <cstdio>

using namespace RushGround;
constexpr double dt=1./120.;
struct Driver
{
    FRushTrack track;
    FM4Dynamics car;
    double x=0,y=0,hit=0;
    Driver(){ track.Select(FRushTrack::Training); }
    void drive(int ticks,double turn=0,bool gas=true,bool brake=false,bool boost=false)
    {
        for(int i=0;i<ticks;i++){
            AdvanceRushCar(track,car,x,y,hit,dt,turn,gas,brake,false,boost);
            assert(std::isfinite(x+y+car.yaw+car.pitch+car.speed));
            assert(std::abs(x)<LimitX && std::abs(y)<LimitY);
        }
    }
};

void acceleration(bool boost)
{
    Driver d;
    d.x=StartX; d.y=StraightY;
    d.car.fuel=3;
    SprintRun run;
    for(int i=0;i<120*25;i++){
        const double prev=d.x, v=d.car.speed;
        d.drive(1,0,i>=120,false,boost&&i==120);
        run.Tick(dt,prev,d.x,d.y,v,d.car.speed,d.car.nitro>0);
        if(i<120)assert(run.Time==0);
    }
    assert(run.Complete() && !run.Invalid && run.Boosted==boost);
    assert(run.To100>0 && run.From100()>0 && run.TrapKmh>100);
    if(!boost){
        assert(std::abs(run.To100-3.89)<.02 && std::abs(run.From100()-7.91)<.03);
        assert(run.To400m>11 && run.To400m<12 && run.TrapKmh<200);
    }
    std::printf("%s 0-100 %.3f s, 100-200 %.3f s, 400 m %.3f s @ %.1f km/h\n",
        boost?"boost":"stock",run.To100,run.From100(),run.To400m,run.TrapKmh);
    const auto before=run;
    run.Tick(dt,10,9,0,0,100,true);
    assert(!run.Invalid && run.To100==before.To100 && run.To200==before.To200 &&
           run.To400m==before.To400m && run.TrapKmh==before.TrapKmh && run.Boosted==boost);
}

void timing()
{
    SprintRun run;
    run.Tick(dt,TimingLine-.25,TimingLine+.75,StraightY,40,44,false);
    assert(std::abs(run.To400m-.25*dt)<1e-10 && std::abs(run.TrapKmh-41*3.6)<1e-8);
    run={};
    run.Tick(dt,StartX,StartX+.01,StraightY+12,0,1,false);
    assert(run.Invalid);
    run={};
    run.Tick(dt,StartX,StartX-.01,StraightY,0,1,false);
    assert(run.Invalid && !run.Complete());
    acceleration(false);acceleration(true);
}

void steering(int suspension,int dir)
{
    Driver d;
    d.car.suspension=suspension;
    d.drive(120,dir,false);
    assert(d.car.heading==0 && std::abs(d.car.FrontWheelDegrees())>28);
    d.car=FM4Dynamics{};
    d.car.suspension=suspension;
    int ticks=0;
    while(dir*d.car.heading<UE_TWO_PI/2 && ++ticks<600){
        d.car.speed=20/3.6;
        d.drive(1,dir,false);
    }
    assert(ticks<420 && d.y*dir>9 && d.y*dir<12);
    const double turned=dir*d.car.heading;
    d.drive(120,0,false);
    assert(dir*d.car.heading>turned && dir*d.car.heading<turned+.35);
    assert(std::abs(d.car.spin)<.001 && std::abs(d.car.steer)<.001);
    std::printf("setup %d direction %d: U-turn %.2f s, width %.2f m, coast %.2f deg\n",
        suspension,dir,ticks*dt,d.y*dir,(dir*d.car.heading-turned)*360/UE_TWO_PI);
    d.car=FM4Dynamics{};
    d.car.speed=290/3.6; d.car.suspension=suspension;
    d.drive(12,dir);
    d.drive(48,0);
    assert(dir*d.car.heading>0 && dir*d.car.heading<.03);
    d.drive(40,dir);
    const double old=d.car.heading;
    d.drive(6,-dir);
    assert((d.car.heading-old)*dir>0);
    d.drive(42,-dir);
    assert(d.car.spin*dir<0 && std::abs(d.car.heading)<.5);
}

// One full oval lap, steering with left/right keys at 100 ms intervals.
// Start on the middle of the straight and require a return from the far side.
void oval(int suspension,int dir)
{
    Driver d;
    d.car.suspension=suspension;
    d.y=-Radius;
    d.car.heading=d.car.yaw=dir<0 ? UE_TWO_PI*.5 : 0.;
    int turn=0;
    double worst=0;
    bool farSide=false;
    for(int i=0;i<18000;i++){
        if(i%12==0){
            const double dx=d.x-std::clamp(d.x,-Tangent,Tangent);
            const double correction=std::atan(LoopOffset(d.x,d.y)/std::max(10.,d.car.speed*.46));
            const double target=std::atan2(d.y,dx)+dir*(UE_TWO_PI*.25+correction);
            const double error=std::remainder(target-d.car.heading,UE_TWO_PI)-.12*d.car.spin;
            turn=std::abs(error)<.007?0:error>0?1:-1;
        }
        const double last=d.x;
        d.drive(1,turn);
        worst=std::max(worst,std::abs(LoopOffset(d.x,d.y)));
        assert(worst<LaneHalf && !d.hit);
        if(d.y>Radius-LaneHalf)farSide=true;
        if(farSide && d.y<0 && dir*last<0 && dir*d.x>=0){
            std::printf("oval %d / %+d: %.1f m, peak offset %.2f m\n",suspension,dir,d.car.travel,worst);
            assert(std::abs(d.car.travel-(4*Tangent+UE_TWO_PI*Radius))<40.);
            return;
        }
    }
    assert(false && "incomplete oval lap");
}

void reverseAndWalls()
{
    Driver d;
    d.drive(120);
    d.drive(70,0,false,true);
    assert(d.car.speed==0 && !d.car.reverse);
    const double stopped=d.x;
    d.drive(120,1,false,true,true);
    assert(d.car.reverse && d.x<stopped && d.car.heading<0 && d.car.nitro==0);
    d.drive(480,0,false,true);
    assert(d.car.speed<=9. && d.car.SignedSpeed()<0);
    d.drive(180,0,true);
    assert(!d.car.reverse && d.car.speed>0);
    d.car=FM4Dynamics{};
    d.x=LimitX-3;d.car.speed=50;
    d.drive(4);
    assert(d.hit>0 && d.car.speed==0 && d.x==LimitX-2.5);
    d.drive(120,0,false,true);
    assert(d.x<LimitX-3);
    d.track.Select(0);
    d.car=FM4Dynamics{};
    d.x=40;d.y=0;d.car.heading=d.car.yaw=UE_TWO_PI*.5;
    d.drive(120);
    assert(d.x<40 && d.hit==0);
    d.drive(400);
    assert(d.x==0 && d.car.speed==0);
}

void yard()
{
    Driver d;
    for(const auto& gate:Stations){
        auto p=d.track.At(gate.X,gate.Y);
        assert(std::abs(p.X-100*gate.X)<1e-6 && std::abs(p.Y-100*gate.Y)<1e-6);
        assert(d.track.Heading(gate.X)==0 && d.track.Curve(gate.X)==0);
    }
    assert(std::abs(LoopOffset(Tangent+Radius,0))<.001);
    assert(std::abs(LoopOffset(0,-Radius))<.001);
    d.x=BumpX-4;d.y=BumpY;
    d.car.speed=10;
    double high=0,low=0;
    for(int i=0;i<90;i++){
        d.drive(1,0,false);
        high=std::max(high,d.car.pitch);low=std::min(low,d.car.pitch);
    }
    assert(high>.001 && low<-.001);
    d.track.Select(2);assert(d.track.Length()==9600);
    d.track.Select(FRushTrack::Training);assert(d.track.IsTraining());
}

int main()
{
    timing();yard();reverseAndWalls();
    for(int s=0;s<3;s++)for(int dir:{-1,1}){
        steering(s,dir);
        oval(s,dir);
    }
    std::puts("Training 07 checks passed");
}
