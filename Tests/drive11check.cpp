#include "TrackMath.h"
#include "RushMotion.h"
#include "DrivingInput.h"
#include "TimeTrial.h"
#include "CameraController.h"
#include <cassert>
#include <cstdio>

constexpr double dt=FRaceSession::Step;
struct PassResult{double progress,fuel,hit,extension;};
PassResult straight(bool weave,bool dump){
    FRushTrack track;track.Select(3);
    FM4Dynamics c;c.speed=45.;c.fuel=3.;
    double s=4190.,side=-2.12,hit=0.,worst=0.;
    c.heading=c.yaw=track.Heading(s);
    for(int i=0;i<1200;i++){
        int f=i/2,turn=0;bool shift=false;
        if(weave)for(int k=0;k<23;k++){
            int start=22*k;
            if(f>=start&&f<start+20)shift=true;
            if(f>=start-(k?2:0)&&f<start+11)turn=k%2?-1:1;
        }
        if(weave&&f>=504&&f<506)turn=-1;
        AdvanceRushCar(track,c,s,side,hit,dt,turn,true,false,shift,i==0||(dump&&(i==300||i==600)));
        worst=std::max(worst,hit);
    }
    std::printf("weave=%d spendAll=%d: %.3fm, fuel %.3f, hit %.3f, extended %.3fs\n",weave,dump,s-4190,c.fuel,worst,c.extended);
    return {s-4190,c.fuel,worst,c.extended};
}

void entries(){
    for(int sign:{-1,1}){
        FM4Dynamics c;c.speed=35;
        for(int i=0;i<15;++i)c.Step(dt,-sign,true,false,false,false,c.heading,0,0);
        auto brake=c;
        c.Step(dt,sign,true,false,false,false,c.heading,.004*sign,0);
        assert(c.drift);
        brake.Step(dt,-sign,false,true,false,false,brake.heading,-.004*sign,0);
        assert(brake.drift);
        FM4Dynamics tap;tap.speed=35;
        tap.Step(dt,sign,true,false,false,false,0,0,0,false,0,0,true);
        assert(tap.drift);
        FM4Dynamics track;track.speed=43;track.tune=0;track.fuel=0;
        for(int i=0;i<120;i++)track.Step(dt,sign,true,false,true,false,track.heading,.004*sign,0);
        assert(!track.drift&&track.fuel>0);
        FM4Dynamics small;small.speed=43;small.tune=1;
        for(int i=0;i<118;i++){
            small.Step(dt,sign,true,false,true,false,small.heading,.004*sign,0);
            assert(std::abs(small.slip)<.3);
        }
        assert(!small.drift);
        FM4Dynamics expert;expert.speed=45;expert.aid=2;
        auto basic=expert;basic.aid=0;
        for(auto* v:{&expert,&basic})
            for(int i=0;i<114;i++)v->Step(dt,sign,true,false,false,false,v->heading,0,0,false,0,0,true);
        assert(expert.wipeout>0&&basic.wipeout==0);
        FM4Dynamics late;late.speed=54;late.aid=2;late.tune=3;
        for(int i=0;i<110;i++)late.Step(dt,sign,true,false,true,false,late.heading,.008*sign,0);
        assert(!late.wipeout);
        late.Step(dt,-sign,true,false,false,false,late.heading,.008*sign,0);
        assert(late.wipeout>0&&!late.drift);
        for(int i=0;i<160;i++)late.Step(dt,0,false,false,false,false,late.heading,0,0);
        assert(late.wipeout==0);

    }
    FDrivingInput edges;edges.Push(.001,FDrivingInput::Space,true);edges.Push(.002,FDrivingInput::Space,false);
    assert(edges.Read(dt).Hand&&!edges.Read(2*dt).Hand);
}
void handling(){
    for(int i=0;i<720;i++)assert(FVehicleConfig::Decode(i).Key()==i);
    double angles[4];
    for(int drive=0;drive<4;++drive){
        FM4Dynamics c;c.speed=34;c.drive=drive;
        for(int i=0;i<54;++i)c.Step(dt,1,true,false,false,false,c.heading,0,0);
        angles[drive]=c.heading;
        std::printf("drive %d heading %.5f front %.4f rear %.4f\n",drive,c.heading,c.axles.front,c.axles.rear);
        for(int j=0;j<drive;++j)assert(std::abs(c.heading-angles[j])>.00001);
    }
    FM4Dynamics a,b;a.speed=b.speed=64;
    for(int i=0;i<48;i++){
        a.Step(dt,1,true,false,false,false,0,0,0,true);
        b.Step(dt,1,true,false,false,false,0,0,0,false);
        assert(a.speed==b.speed&&a.heading==b.heading);
    }
    // Check a matching tangent via both actual movement paths, not just Step.
    FRushTrack route,ground;route.Select(3);ground.Select(FRushTrack::Training);
    for(int mode=0;mode<3;mode++){
        FM4Dynamics r,g;
        double s=4300.,x=-1000.,side=0.,y=RushGround::StraightY,h=0.,h2=0.;
        r.aid=g.aid=mode;r.speed=g.speed=55.;
        const double axis=route.Heading(s);
        r.yaw=r.heading=axis;
        for(int i=0;i<75;i++){
            const double steer=i<19?1.:i<34?-1.:0.;
            AdvanceRushCar(route,r,s,side,h,dt,steer,true,false,false,false);
            AdvanceRushCar(ground,g,x,y,h2,dt,steer,true,false,false,false);
            assert(!h&&!h2&&std::abs(r.heading-axis-g.heading)<.0001);
        }
    }
    FAxleGrip abs,locked;
    FVehicleConfig model;
    abs.Solve(model,-11.,0.,15.,16.5,true,false,1.);
    model.absOn=false;
    locked.Solve(model,-11.,0.,15.,16.5,true,false,1.);
    assert(abs.front>locked.front&&abs.rear>locked.rear);
    auto normal=FChaseLens::Evaluate(a,0,0,false,true);
    auto boost=FChaseLens::Evaluate(a,0,1,false,true);
    a.reverse=true;
    auto reverse=FChaseLens::Evaluate(a,0,0,false,true);
    assert(std::abs(std::cos(reverse.angle-normal.angle)+1.)<1.e-8);
    assert(boost.distance>normal.distance&&boost.periphery>0&&normal.periphery==0);
}
void impacts(){
    FRushTrack t;t.Select(3);
    double prior=100.;
    for(double ang:{.10,.45,1.38}){
        double s=4300,side=8.,hit=0;
        FM4Dynamics c;c.speed=49;c.heading=t.Heading(s)+ang;c.yaw=c.heading;
        AdvanceRushCar(t,c,s,side,hit,dt,0,true,false,false,false);
        assert(hit>0&&c.speed<prior&&c.impactCooldown>0);
        std::printf("impact %d speed %.2f m/s\n",int(c.impact),c.speed);
        prior=c.speed;
    }
    FM4Dynamics c;c.speed=43;
    for(int k=0;k<60;k++)c.Step(dt,1,true,false,true,false,c.heading,.006,0);
    const double before=c.fuel;
    double s=443.,side=8.,hit=0;c.heading=t.Heading(s)+.1;
    AdvanceRushCar(t,c,s,side,hit,dt,1,true,false,true,false);
    assert(c.impactCooldown>0&&c.fuel==before&&!c.drift);
    for(int k=0;k<240;k++){
        side=8.;c.heading=t.Heading(s)+.07;
        AdvanceRushCar(t,c,s,side,hit,dt,1,true,false,k%20<17,false);
        assert(c.fuel==before&&!c.pending&&!c.mini&&c.window==0.);
    }
    FM4Dynamics grip;grip.speed=45;grip.fuel=.0;
    for(int i=0;i<96;i++)grip.Step(dt,.35,true,false,false,false,grip.heading,.005,0);
    for(int i=0;i<25;i++)grip.Step(dt,0,true,false,false,false,grip.heading,.002,0);
    const double entry=grip.fuel;
    std::printf("Gripping bend, before exit %.4f, yaw rate %.3f\n",entry,grip.spin);
    auto messy=grip;
    for(int i=0;i<60;i++){
        grip.Step(dt,0,true,false,false,false,grip.heading,0,0);
        messy.Step(dt,0,true,false,false,false,messy.heading-.38,0,0);
    }
    assert(entry>0&&grip.fuel>entry&&messy.fuel==entry);
}
void tidyWeave(double baseline,bool dump){
    FRushTrack track;track.Select(3);
    FM4Dynamics c;c.speed=45.;c.fuel=3.;
    double s=4190.,side=-2.12,hit=0.,wide=0.;
    c.heading=c.yaw=track.Heading(s);
    int count=0;
    for(int i=0;i<1200;i++){
        const int phase=i%120;
        const int sign=(i/120)%2?-1:1;
        const double error=track.Heading(s)-c.heading-.16*c.spin-std::atan2(side+2.12,c.speed*.44);
        const int turn=phase<10?sign:phase<22?-sign:std::abs(error)<.006?0:error>0?1:-1;
        bool old=c.drift;
        AdvanceRushCar(track,c,s,side,hit,dt,turn,true,false,phase<10,i==0||(dump&&(i==300||i==600)));
        if(c.drift&&!old)count++;
        wide=std::max(wide,std::abs(side));
        assert(!hit&&c.extended==0&&!c.mini);
    }
    std::printf("clean weave %d drifts progress %.3fm max lateral %.3fm, fuel %.3f, no wall\n",count,s-4190,wide,c.fuel);
    assert(count>=8&&s-4190<baseline&&c.fuel==(dump?0:2));
}
// Miaofengshan, 147-degree left. Both drivers have the same entry and
// feedback control on exit, with permission to spend a bottle at 1265 m.
void hairpin(){
    FRushTrack track;track.Select(2);
    double times[3]={};
    int run=0;
    for(int shiftTicks:{0,38,190}){
        FM4Dynamics c;c.speed=41.;
        double s=1096.,side=2.,hit=0.,apex=0.;
        c.heading=c.yaw=track.Heading(s);
        int turn=0,slides=0;
        for(int i=0;i<1400&&s<1370.;++i){
            const bool shift=i<shiftTicks;
            if(i%6==0){
                const double err=c.speed*.33*track.Curve(s+.33*c.speed)-std::atan2(side,std::max(15.,c.speed*.55))
                    -(c.heading-track.Heading(s))-.19*c.spin;
                turn=std::abs(err)<.007?0:err>0?1:-1;
            }
            if(shift)turn=i%20<6?-1:0;
            if(!apex&&s>1265.)apex=c.fuel;
            AdvanceRushCar(track,c,s,side,hit,dt,turn,true,false,shift,c.fuel>=1.&&s>1265.);
            assert(!hit);
            slides+=c.drift;
            times[run]+=dt;
        }
        assert(s>=1370&&((run==2)==(c.nitro>0)));
        if(run==0)assert(!slides&&apex>.55);
        if(run==2)assert(slides>180&&apex>=1.);
        std::printf("Hairpin: drift %.2fs, charge before C %.3f, %.3fs to 1370m, %.2f km/h, no wall\n",
            slides*dt,apex,times[run],c.speed*3.6);
        ++run;
    }
    assert(times[2]<times[0]&&times[2]<times[1]);
}
void records(){
    FRushTrack track;track.Select(3);
    FM4Dynamics car;
    double s=0,side=-2.12,hit=0.;
    int turn=0;
    FRaceSession clock;
    FTimeTrial trial;
    trial.Record(0,s,side,car);
    for(int i=0;i<60000&&s<track.Length();++i){
        if(i%18==0){
            double err=car.speed*.27*track.Curve(s+.31*car.speed)-std::atan2(side,std::max(15.,car.speed*.55))
                      -(car.heading-track.Heading(s))-.14*car.spin;
            turn=std::abs(err)<=.012?0:err>0?1:-1;
        }
        double prev=s;
        const double reached=AdvanceRushCar(track,car,s,side,hit,dt,turn,true,false,false,false);
        bool done=s>=track.Length();
        clock.Tick(true,done?FRaceSession::Crossing(prev,reached,track.Length()):1.);
        trial.Record(clock.Elapsed,s,side,car,done);
    }
    assert(s==track.Length()&&trial.Candidate(clock,true,false,s));
    assert(!trial.Candidate(clock,false,false,s)&&!trial.Candidate(clock,true,true,s));
    clock.Practice=true;assert(!trial.Candidate(clock,true,false,s));clock.Practice=false;
    clock.Truncated=1;assert(!trial.Candidate(clock,true,false,s));clock.Truncated=0;
    const auto bytes=trial.run.size()*sizeof(FGhostPose);
    assert(!trial.Read(trial.run.data(),bytes-1,s));
    assert(trial.Read(trial.run.data(),bytes,s));
    assert(!trial.Candidate(clock,true,false,s));
    assert(trial.At(0).s==0&&trial.At(999.).s==s);
    for(const auto& f:trial.run)assert(trial.At(f.time).s==f.s);
    const auto midpoint=trial.At((trial.run[110].time+trial.run[111].time)*.5);
    assert(std::abs(midpoint.s-(trial.run[110].s+trial.run[111].s)*.5)<1.e-8);
    trial.run[12].s=NAN;
    assert(!trial.Read(trial.run.data(),bytes,s)&&trial.Best()==clock.Elapsed);
    std::printf("Trial %.6fs, %zu poses, interpolation and eligibility OK\n",clock.Elapsed,trial.best.size());
}
int main(){
    for(bool dump:{false,true}){
        auto a=straight(false,dump),b=straight(true,dump);
        assert(a.progress>b.progress&&b.fuel==a.fuel&&b.extension==0.);
        tidyWeave(a.progress,dump);
    }
    hairpin();entries();handling();impacts();records();
}
