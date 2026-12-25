#include "TrackMath.h"
#include "RushMotion.h"
#include "RaceSession.h"
#include "DrivingInput.h"
#include <cassert>
#include <cstdio>
#include <array>

using Input=FDrivingInput;
using Race=FRaceSession;

static auto Replay(int fps)
{
    Race clock;
    Input keys;
    FRushTrack track;
    track.Select(3);
    FM4Dynamics car;
    car.fuel=2.;
    double s=4300.,side=-2.12,hit=0;
    struct Event {double time;int key;bool pressed;};
    const Event log[]={{.001,Input::W,true},{.821,Input::C,true},{.822,Input::C,false},
        {1.123,Input::D,true},{1.176,Input::D,false},{1.225,Input::A,true},
        {1.292,Input::A,false},{1.345,Input::W,false},{1.351,Input::W,true},
        {2.001,Input::S,true},{2.123,Input::S,false}};
    size_t k=0;
    int ticks=0;
    const double start=200000.;
    for(int i=0;i<=3*fps;++i){
        const double now=double(i)/fps;
        while(k<std::size(log)&&log[k].time<=now){
            keys.Push(start+log[k].time,log[k].key,log[k].pressed);
            ++k;
        }
        clock.Frame(start+now);
        double end;
        while(clock.Next(end)){
            auto in=keys.Read(end);
            if(in.Lift)car.ReleaseThrottle();
            AdvanceRushCar(track,car,s,side,hit,Race::Step,in.Turn,in.Gas,in.Brake,in.Shift,in.Boost);
            clock.Tick(in.Gas||in.Brake||car.speed>0);
            ++ticks;
        }
    }
    assert(ticks==360&&clock.Eligible()&&std::abs(clock.Elapsed-3)<1e-8);
    assert(car.fuel<2&&car.speed>1&&s>4301);
    return std::array{s,side,car.heading,car.speed,car.fuel,car.nitro,clock.Elapsed};
}

int main()
{
    const auto expected=Replay(120);
    for(int fps:{15,24,30,60,75,90,144,240})assert(Replay(fps)==expected);
    Race session;
    double end;
    session.Frame(0.);
    session.Frame(3.,false);
    assert(session.Eligible()&&!session.CanRecord(false));
    int warmup=0;
    while(session.Next(end))++warmup;
    assert(warmup==14&&session.SlowFrames==0);
    session={};
    session.Frame(3.);
    session.Frame(3.12);
    assert(session.Eligible()&&session.SlowFrames==1);
    while(session.Next(end))session.Tick(true);
    assert(session.CanRecord(true));
    session.Suspend();
    session.Frame(100.);
    assert(!session.Next(end)&&session.Eligible());
    session.Frame(100.3);
    assert(session.Truncated==1&&!session.Eligible()&&std::abs(session.Lost-.18)<1e-9);
    int steps=0;
    while(session.Next(end))++steps;
    assert(steps<=15);
    session={};
    assert(session.Eligible()&&session.Elapsed==0&&session.Lost==0);
    session.Practice=true;
    assert(!session.Eligible());
    session.Tick(true,Race::Crossing(9.8,10.6,10.));
    assert(std::abs(session.Elapsed-Race::Step*.25)<1e-10);

    RushGround::SprintRun strip;
    strip.Interrupt();
    assert(!strip.Invalid);
    strip.Time=1;
    strip.Interrupt();
    assert(strip.Invalid&&strip.TimingFault);
    strip={};
    strip.Time=11;
    strip.To200=9;
    strip.To400m=11;
    strip.Interrupt();
    assert(strip.Complete()&&!strip.Invalid&&!strip.TimingFault);

    Input input;
    input.Push(.001,Input::W,true);
    input.Push(.002,Input::W,false);
    assert(input.StartRequested()&&input.Read(.008).Gas&&!input.StartRequested());
    input.Push(.01,Input::W,true);
    input.Push(.02,Input::Up,true);
    input.Push(.03,Input::W,false);
    input.Push(.04,Input::Up,false);
    input.Push(.041,Input::Up,true);
    assert(!input.Read(.009).Gas);
    assert(input.Read(.018).Gas);
    auto a=input.Read(.033);
    assert(a.Gas&&!a.Lift);
    a=input.Read(.042);
    assert(a.Gas&&a.Lift);
    assert(!input.Read(.050).Lift);
    input.Push(.052,Input::C,true);
    input.Push(.053,Input::C,false);
    assert(input.Read(.06).Boost&&!input.Read(.07).Boost);
    input.Push(.079,Input::Left,true);
    input.Push(.08,Input::Left,false);
    input.Sync();
    assert(input.Read(.1).Turn==0);
    input.Flush();
    assert(!input.Read(.11).Gas);
    std::puts("Race 09: identical 120 Hz replay at 15–240 FPS, pause, clipping, finish, input edges OK");
}
