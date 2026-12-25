#include "M4Dynamics.h"
#include <cassert>
#include <cstdio>

static void step(FM4Dynamics& c,int count,int sign,int turn,bool throttle,bool shift,bool brake=false){
    for(int i=0;i<count;i++)c.Step(1./120,turn,throttle,brake,shift,false,c.heading,.008*sign,0);
}
int main(){
    int matrix=0;
    for(int suspension=0;suspension<3;suspension++)for(int sign:{-1,1})for(int kmh:{100,180,290})
    for(int duration:{24,54,144})for(int lift:{1,9,23})for(int hold=0;hold<4;++hold){
        FM4Dynamics c;
        c.suspension=suspension;c.speed=kmh/3.6;
        step(c,duration,sign,sign,true,true);
        const int turn=hold&2?sign:0;
        step(c,lift,sign,turn,false,hold&1);
        const bool maintaining=c.drift&&std::abs(c.slip)>.21&&turn==sign;
        step(c,1,sign,turn,true,hold&1);
        if(maintaining)assert(!c.mini);
        step(c,40,sign,-sign,true,false);
        for(int j=0;j<7;j++){
            c.ReleaseThrottle();
            step(c,6,sign,0,true,false);
            assert(c.chain<=1);
        }
        ++matrix;
    }
    std::printf("%d lift cases: angle, speed, suspension, release and duplicate suppression OK\n",matrix);
    int runs=0;
    for(int suspension=0;suspension<3;suspension++)for(int sign:{-1,1})for(int tune:{2,3,4}){
        FM4Dynamics c;
        c.tune=tune;c.suspension=suspension;c.speed=48;
        step(c,60,sign,sign,true,true);
        assert(c.drift&&std::abs(c.slip)>.26&&c.fuel>.55);
        double full=std::abs(c.slip);
        step(c,10,sign,sign,false,true);
        assert(std::abs(c.slip)<full&&c.drift);
        step(c,1,sign,sign,true,true);
        assert(c.drift&&!c.mini&&c.chain==0);
        step(c,27,sign,sign,true,true);
        assert(!c.mini&&std::abs(c.slip)>.26);
        auto stop=c;
        step(stop,22,sign,0,false,false,true);
        assert(!stop.drift&&!stop.mini&&!stop.window);
        step(c,36,sign,-sign,true,false);
        assert(!c.drift&&c.window>0&&!c.mini);
        auto expired=c;
        step(expired,130,sign,0,false,false);
        step(expired,2,sign,0,true,false);
        assert(!expired.mini);
        c.ReleaseThrottle();
        step(c,1,sign,0,true,false);
        assert(c.mini>0&&c.chain==1);
        c.ReleaseThrottle();step(c,1,sign,0,true,false);
        assert(c.chain==1);
        step(c,23,sign,0,true,false);
        step(c,67,-sign,-sign,true,true);
        step(c,40,-sign,sign,true,false);
        step(c,3,-sign,0,false,false);
        step(c,1,-sign,0,true,false);
        assert(c.chain==2);
        ++runs;
    }
    std::printf("%d runs: sustained throttle, lift, recovery, one-shot payment, cancelled and chained slides OK\n",runs);
}
