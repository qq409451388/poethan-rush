#include "M4Dynamics.h"
#include "TrackMath.h"
#include "RushMotion.h"
#include <cassert>
#include <cmath>
#include <cstdio>

void catalog()
{
    constexpr int Expected[]={5,2,1,4};
    static_assert(RushCourses::SelectableCount==4);
    for(int i=0;i<4;++i){
        assert(RushCourses::IdAtRow(i)==Expected[i]);
        assert(RushCourses::RowOf(Expected[i])==i);
        assert(RushCourses::Cycle(Expected[i],1)==Expected[(i+1)%4]);
        assert(RushCourses::Cycle(Expected[i],-1)==Expected[(i+3)%4]);
    }
    for(int id:{0,3,-1,6})assert(!RushCourses::IsSelectable(id));
    assert(RushCourses::IdAtRow(-1)==-1&&RushCourses::IdAtRow(4)==-1);
    assert(RushCourses::Cycle(3,1)==5);
    assert(RushCourses::IsPreview(5)&&!RushCourses::IsPreview(1));
}

void geometry(FRushTrack& t)
{
    t.Select(RushCourses::Zhongguancun);
    assert(t.Id==5&&t.IsPreview()&&!t.IsTraining());
    assert(t.Length()==8600.&&t.Half()==9.&&t.Practice()==5508.);
    double peak=0,grade=0,minStep=10,maxStep=0,maxHeading=0;
    std::vector<FVector> pts;
    for(int s=0;s<=RushZgc::Length;++s){
        const auto a=t.At(s), l=t.At(s,-9.),r=t.At(s,9.);
        const auto& p=RushZgc::Samples[s];
        assert(std::abs(a.X*.01-p.X)<1e-8&&std::abs(a.Y*.01-p.Y)<1e-8&&std::abs(a.Z*.01-p.Z)<1e-8);
        assert(std::abs(t.Heading(s)-p.Heading)<1e-9);
        assert(std::abs(std::hypot(l.X-r.X,l.Y-r.Y)*.01-18.)<1e-8);
        assert(std::isfinite(t.Curve(s)+t.Grade(s)));
        peak=std::max(peak,std::abs(t.Curve(s)));grade=std::max(grade,std::abs(t.Grade(s)));
        if(!pts.empty()){
            const auto& b=pts.back();double d=std::hypot(a.X-b.X,a.Y-b.Y)*.01;
            minStep=std::min(minStep,d);maxStep=std::max(maxStep,d);
            maxHeading=std::max(maxHeading,std::abs(t.Heading(s)-t.Heading(s-1)));
        }
        pts.push_back(a);
    }
    assert(minStep>.99&&maxStep<1.001&&peak<.033&&peak>.025&&grade<.05&&maxHeading<.04);
    double nearest=1e30;
    for(int s=0;s<=RushZgc::Length;s+=2)for(int j=0;j<=s-100;j+=2)
        nearest=std::min(nearest,std::hypot(pts[s].X-pts[j].X,pts[s].Y-pts[j].Y)*.01);
    assert(nearest>65.);
    // Endpoint extensions do not clamp road XY to a single degenerate quad.
    assert(std::hypot(t.At(-20).X-t.At(0).X,t.At(-20).Y-t.At(0).Y)>1900.);
    assert(std::hypot(t.At(8620).X-t.At(8600).X,t.At(8620).Y-t.At(8600).Y)>1900.);
    // Retired tracks retain independent legacy IDs and geometry for diagnostics only.
    t.Select(0);assert(t.Length()==16000.);
    t.Select(3);assert(t.Length()==10500.);
    t.Select(5);assert(t.Length()==8600.);
    std::printf("ZGC: 8600 m, step %.5f..%.5f m, min radius %.2f m, max grade %.2f%%, sampled nonlocal separation %.2f m\n",minStep,maxStep,1/peak,grade*100.,nearest);
}

bool drive(const FRushTrack& t,int suspension,int interval,double speedLimit)
{
    constexpr double dt=1./120.;
    FM4Dynamics car;car.suspension=suspension;
    double s=0,side=-2.12,hit=0,minMargin=100,seconds=0,peak=0;
    int turn=0;bool gas=true,brake=false;
    for(int frame=0;frame<120000&&s<t.Length();++frame){
        const double heading=t.Heading(s);
        if(frame%interval==0){
            const double error=car.speed*.27*t.Curve(s+.31*car.speed)
                -std::atan2(side,std::max(15.,car.speed*.55))-(car.heading-heading)-.14*car.spin;
            turn=std::abs(error)<=.012?0:error>0?1:-1;
            double upcoming=.001;
            for(double d=0;d<=std::max(70.,car.speed*3.);d+=4.)
                upcoming=std::max(upcoming,std::abs(t.Curve(s+d)));
            const double target=std::min(speedLimit,std::sqrt(12./upcoming));
            gas=car.speed<target;
            brake=car.speed>target+1.5;
        }
        AdvanceRushCar(t,car,s,side,hit,dt,turn,gas,brake,false,false);
        const double border=t.Half()-1.1-1.03*std::abs(std::sin(car.yaw-heading));
        minMargin=std::min(minMargin,border-std::abs(side));seconds+=dt;
        peak=std::max(peak,car.speed*3.6);
        if(hit>0||minMargin<=0.)break;
    }
    const bool passed=s>=t.Length()&&minMargin>0.&&hit==0.;
    std::printf("  %s %d ms suspension %d braking @ %.1f km/h max, %.2f s; station %.1f, clearance %.2f m\n",
        passed?"PASS":"FAIL",int(interval*1000/120),suspension,peak,seconds,s,minMargin);
    return passed;
}

int main(){
    catalog();
    FRushTrack t;geometry(t);
    // Conservative braking, not a claim of race balance or live driving quality.
    int failed=0;
    for(int suspension=0;suspension<3;++suspension){
        failed+=!drive(t,suspension,12,50.);
        failed+=!drive(t,suspension,18,50.);
    }
    return failed?1:0;
}
