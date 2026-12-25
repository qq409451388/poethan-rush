#include "M4Dynamics.h"
#include <cassert>
#include <cstdio>
#include <initializer_list>
constexpr double stepTime=1./120;
void press(FM4Dynamics& car,int n,double dir=0,bool gas=true,bool shift=false,bool boost=false,bool brake=false)
{
    for (int i=0;i<n;++i) {
        car.Step(stepTime,dir,gas,brake,shift,boost,0,0,0);
        assert(car.speed>=0 && car.speed<=350/3.6+1e-6);
        assert(car.gear>0 && car.gear<=8 && car.rpm<=7250 && car.rpm>=890);
        assert(car.fuel>=0 && car.fuel<=FM4Dynamics::NitroCapacity && std::abs(car.steer)<=1);
        assert(std::isfinite(car.yaw+car.heading+car.spin+car.heave+car.pitch+car.roll+car.travel));
    }
}
int main()
{
    FM4Dynamics car;
    assert(car.fuel==.55 && car.suspension==1 && car.gear==1);
    int ticks=0;
    for (double limit : {100.,200.,290.}) {
        while (car.speed*3.6<limit-1e-7 && ticks<100*120) { press(car,1); ++ticks; }
        std::printf("0-%.0f %.3f s %.2f m gear %d\n",limit,ticks*stepTime,car.travel,car.gear);
        assert(ticks<100*120);
    }
    assert(std::abs(ticks*stepTime-36.97)<.02);
    auto band=[&](int limit,int steps){
        double lo=500,hi=0;int changes=0;
        for(int i=0;i<steps;++i){
            const double prev=car.speed*3.6;
            press(car,1);
            const double km=car.speed*3.6;
            lo=std::min(lo,km);hi=std::max(hi,km);
            changes+=std::round(prev)!=std::round(km);
        }
        std::printf("governor %.3f - %.3f, %d readout changes over %.2f s\n",lo,hi,changes,steps*stepTime);
        assert(lo>limit-.9&&lo<limit-.5&&std::abs(hi-limit)<.00001&&changes>=2);
    };
    band(290,1200);
    car.fuel=1;
    press(car,1,0,true,false,true);
    assert(car.nitro==FM4Dynamics::NitroDuration && car.fuel==0);
    press(car,225);band(350,62);
    std::printf("nitro %.2f km/h\n",car.speed*3.6);
    assert(std::round(car.speed*3.6)>=349);
    press(car,120);
    assert(car.nitro==0 && car.speed*3.6<350);
    press(car,800,0,false,false,false,true);
    assert(car.braking && car.speed==0);
    double prevPitch=10;
    for (int s=0;s<3;++s) {
        car=FM4Dynamics{};
        car.suspension=s;
        car.speed=290/3.6;
        press(car,43,1);
        press(car,5,-1);
        assert(car.spin>0 && car.roll>0);
        int count=5;
        while (car.spin>0 && count<120) { press(car,1,-1); ++count; }
        std::printf("setup %d counter %.3f s ",s,count*stepTime);
        assert(count<60);
        car=FM4Dynamics{};
        car.suspension=s;
        car.speed=290/3.6;
        press(car,54,0,false,false,false,true);
        std::printf("braking pitch %.5f rad\n",car.pitch);
        assert(car.pitch<0 && -car.pitch<prevPitch);
        prevPitch=-car.pitch;
        for (int dir : {-1,1}) {
            car=FM4Dynamics{};
            car.suspension=s;
            car.speed=290/3.6;
            // A long slide straight down a straight can no longer farm fuel.
            press(car,17,dir,true,true);
            press(car,343,0,true,true);
            assert(car.drift&&car.fuel==.55&&car.slip*dir>.27);
            press(car,24,-dir);
            assert(!car.drift&&car.window==0);
            press(car,9,0,false);press(car,17);
            assert(car.mini==0&&car.chain==0);
            press(car,240);
            assert(car.chain==0 && car.window==0);
        }
    }
    car=FM4Dynamics{};
    car.Step(stepTime,0,true,false,false,false,3.13,0,0);
    assert(std::abs(car.yaw-3.13)<1e-12);
    car.speed=50;
    double angle=3.13;
    for (int j=0;j<120;++j) {
        const double before=car.heading;
        car.Step(stepTime,0,true,false,false,false,std::remainder(angle,6.283185307179586),.005,0);
        assert(std::abs(car.heading-before)<.01);
        angle+=car.speed*stepTime*.005;
    }
    assert(car.heading<angle-.05);
    std::puts("M4 dynamics tests passed");
}
