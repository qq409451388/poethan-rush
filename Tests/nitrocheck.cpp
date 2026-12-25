#include "M4Dynamics.h"
#include <cassert>
#include <cstdio>
static constexpr double step=1./120.;
int main(){
    for(int tune=0;tune<5;++tune){
        FM4Dynamics c;c.tune=tune;c.fuel=2.75;
        c.Begin(step,true,false,c);
        assert(c.fuel==1.75&&c.nitro==c.Duration(c));
        for(int i=0;i<90;i++)c.Begin(step,true,false,c);
        const double before=c.fuel+c.nitro/c.Duration(c);
        c.Collect(.2,true,c);
        assert(c.pending>0&&c.extended>0&&c.fuel==1.75);
        assert(std::abs(c.fuel+c.pending+c.nitro/c.Duration(c)-before-.2*c.Tune().charge)<1.e-9);
        const double stored=c.pending;
        c.Settle();
        assert(c.fuel==1.75+stored&&!c.pending);
        c.fuel=3.;
        const double active=c.nitro;
        c.Collect(.07,true,c);
        assert(c.nitro>active&&c.fuel==3&&!c.pending);
        for(int i=0;i<400;i++)c.Begin(step,true,false,c);
        assert(!c.nitro&&c.fuel==3);
        c.Begin(step,false,false,c);c.Begin(step,true,false,c);
        assert(c.nitro>0&&c.fuel==2.);
        c.large=true;c.nitro=0;
        for(int i=0;i<120;i++)c.Begin(step,true,false,c);
        double remaining=c.fuel;
        c.Begin(step,false,false,c);
        assert(c.fuel==remaining&&remaining<2&&!c.nitro);
        c.Begin(step,true,false,c);
        c.Collect(.1,true,c);
        assert(c.nitro>0&&c.fuel>remaining&&c.pending==0);
    }
    for(bool large:{false,true}){
        FM4Dynamics slide;slide.large=large;slide.speed=49.;slide.fuel=1.2;
        for(int k=0;k<600;k++){
            slide.Step(step,1,true,false,true,true,slide.heading,.009,0);
            assert(slide.nitro>0&&slide.drift&&slide.fuel+slide.pending<=3.+1.e-9);
        }
        std::printf("5s steady slip large=%d: %.3f fuel, %.3f pending, %.3fs left\n",
            large,slide.fuel,slide.pending,slide.nitro);
        if(large)assert(slide.fuel>1.2&&!slide.pending);
        else{
            assert(slide.pending>1.&&slide.fuel<1.);
            for(int k=0;k<40;k++)slide.Step(step,-1,true,false,false,false,slide.heading,.009,0);
            assert(!slide.drift&&!slide.pending&&slide.fuel>1.&&slide.nitro>0);
            const double extension=slide.extended;
            for(int k=0;k<30;k++)slide.Step(step,0,true,false,false,false,slide.heading,.009,0);
            for(int k=0;k<75;k++)slide.Step(step,1,true,false,true,false,slide.heading,.009,0);
            assert(slide.drift&&slide.extended>extension);
        }
    }
    FM4Dynamics full;full.fuel=2.1;full.pending=.85;
    full.Collect(.2,true,full);
    assert(full.fuel+full.pending==3.);
    full.Settle();assert(full.fuel==3.&&!full.pending);
    FM4Dynamics c;c.fuel=.99;
    c.Begin(step,true,false,c);c.Collect(.3,false,c);c.Begin(step,true,false,c);
    assert(c.fuel>1&&!c.nitro);
    c.Begin(step,false,false,c);c.Begin(step,true,true,c);
    assert(!c.nitro);
    std::puts("Five presets: manual use, reserve, split extension, full storage and continuous tank OK");
}
