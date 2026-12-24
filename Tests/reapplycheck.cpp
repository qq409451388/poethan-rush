#include "M4Dynamics.h"
#include <cstdio>
#include <initializer_list>
#include <cmath>
using Car=FM4Dynamics;
constexpr double dt=1./120.;
void run(Car& c,int frames,int turn=0,bool gas=true,bool shift=false,bool brake=false){
    for(int k=0;k<frames;k++) c.Step(dt,turn,gas,brake,shift,false,0.,0.,0.);
}
struct Checks {
    const char* name;
    int count=0, fail=0;
    void check(bool ok){
        ++count;
        if (!ok) ++fail;
    }
    void print() const {
        std::printf("%-40s %d/%d passed\n",name,count-fail,count);
    }
};
bool betweenSteps(Car c, int side){
    run(c,36,side,true,true);
    if(!c.SlideReady() || c.WaitingForGas()) return false;
    c.ReleaseThrottle();
    if(!c.WaitingForGas()) return false;
    run(c,1);
    if(c.mini<=0 || c.chain!=1 || c.SlideReady()) return false;
    c.ReleaseThrottle();
    run(c,1);
    return c.chain==1;
}
int main(){
    Checks start{"drift at start, no free boost"},noCounter{"no counter: boost on first gas tick"},
        once{"no repeated boost in one drift"},manual{"manual counter retains boost"},chain{"two no-counter drifts, alternating"},
        straight{"straight, normal turn, no re-press"},brake{"brake cancels drift"},combo{"manual + no-counter, both orders"},
        slow{"too slow for drift"},expired{"gas long after slide has expired"},
        tap{"quick Shift tap then gas lift & tap"},coast{"no boost for first gas press"},
        gasHeld{"holding gas never triggers a boost"},sameTick{"gas release and press between ticks"};
    for(int profile=0;profile<3;++profile)for(int dir:{-1,1})for(int kmh:{100,180,290}){
        Car initial;
        initial.suspension=profile;
        initial.speed=kmh/3.6;
        run(initial,30);
        for(int duration:{24,54,144})for(int lift:{1,9,23})for(int hold=0;hold<4;hold++){
            const bool shift=(hold&1)!=0;
            const int steer=(hold&2)?dir:0;
            Car c=initial;
            run(c,24,dir,true,true);
            run(c,duration-24,0,true,true);
            run(c,lift,steer,false,shift);
            start.check(c.drift && c.mini==0 && c.chain==0);
            const double v=c.speed;
            run(c,1,steer,true,shift);
            bool ok=c.mini>0 && c.chain==1 && c.speed>v && c.nitro==0;
            noCounter.check(ok);
            if(ok){
                double timer=c.mini;
                for(int j=0;j<7;j++){
                    run(c,3,steer,false,shift);
                    run(c,4,steer,true,shift);
                    ok=ok && c.chain==1 && c.mini<=timer+.0001;
                    timer=c.mini;
                }
                run(c,28,-dir);
                run(c,6,0,false);
                run(c,1);
                once.check(ok && c.chain==1 && c.mini==0);
            }
        }
        for(int mask=0;mask<4;++mask){
            Car c=initial;
            bool ok=true;
            for(int k=0;k<2;k++){
                const int side=k?-dir:dir;
                run(c,36,side,true,true);
                if(mask&(1<<k)) run(c,27,-side);
                run(c,9,0,false);
                run(c,1);
                ok=ok && c.mini>0 && c.chain==k+1;
                run(c,42);
            }
            (mask==0?chain:mask==3?manual:combo).check(ok);
        }
        for(int t:{0,dir}){
            Car c=initial;
            run(c,40,t);run(c,8,t,false);run(c,30,t);
            straight.check(!c.drift && c.mini==0 && c.chain==0);
        }
        Car c=initial;
        run(c,36,dir,true,true);
        run(c,42,0,false);
        straight.check(c.chain==0 && c.mini==0);
        run(c,320,0,false);run(c,6);
        expired.check(c.chain==0 && c.mini==0);
        c=initial;run(c,33,dir,true,true);run(c,8,0,false,false,true);run(c,12);
        brake.check(c.chain==0 && c.mini==0);
        c=initial;c.speed=1;run(c,30,dir,true,true);run(c,6,0,false);run(c,2);
        slow.check(!c.drift && c.chain==0 && c.mini==0);
        c=initial;run(c,4,dir,true,true);run(c,27,dir);run(c,7,0,false);run(c,1);
        tap.check(c.mini>0 && c.chain==1);
        c=initial;run(c,12,0,false);run(c,45,dir,false,true);run(c,11);
        coast.check(c.mini==0 && c.chain==0);
        c=initial;run(c,1,0,false);run(c,70,dir,true,true);run(c,120);
        gasHeld.check(c.mini==0 && c.chain==0);
        sameTick.check(betweenSteps(initial,dir));
    }
    int failed=0;
    for(auto c:{start,noCounter,once,manual,chain,straight,brake,combo,slow,expired,tap,coast,gasHeld,sameTick}){
        c.print();failed+=c.fail;
    }
    return failed?1:0;
}
