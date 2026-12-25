#pragma once
#include "NitroSystem.h"

// Fixed-step M4 model. All angles in radians, positions in metres.
// Call Step at 120 Hz. The caller moves the car along heading, renders yaw,
// and owns road queries and collisions. Positive yaw/steer is a right turn.
class FM4Dynamics : public FVehicleConfig, public FNitroSystem
{
public:
    double speed=0, travel=0, yaw=0, heading=0, spin=0, slip=0, steer=0;
    double roll=0, pitch=0, heave=0, rpm=900, mini=0, window=0;
    FAxleGrip axles;
    int gear=1, chain=0;
    double wipeout=0, impactCooldown=0, miniImpulse=0;
    enum Impact {None,Brush,SideHit,HeadOn};
    Impact impact=None;
    bool drift=false, braking=false, reverse=false;
    double SignedSpeed() const { return reverse ? -speed : speed; }
    double FrontWheelDegrees() const { return steer*MaxWheelDegrees; }

    // Keep speed a magnitude for the tachometer, tyres and boost model.
    // Convert physical keys to drive/brake only once per physics tick.
    void Pedals(double dt,bool& gas,bool& brake)
    {
        reverseWait=brake&&!gas&&!reverse&&speed==0 ? reverseWait+dt : 0;
        if(reverseWait>=.35){
            reverse=true;
            gear=1;
            nitro=mini=window=0;Settle();
            tokens=0;
        }
        if(reverse&&speed==0&&!brake)reverse=false;
        if(reverse){
            const bool stop=gas;
            gas=brake&&!stop;
            brake=stop;
        }
    }

    void WallContact(Impact type=SideHit)
    {
        if(drift)EndSlide(false);
        else Settle();
        if(impactCooldown<=0||type>impact)impact=type;
        impactCooldown=.65;
        wipeout=overload=exitCredit=0.;
        mini=0.;chain=0;
        spin*=.14;
        slip*=.24;
        yaw=heading+slip;
        tokens=0;
        window=tap=0;
    }

    // Also called on a key-up between physics ticks. Only lifting an
    // already held throttle during this drift can arm a direct mini boost.
    void ReleaseThrottle()
    {
        if (gasDown && drift) liftedInSlide=true;
        gasDown=false;
        throttleTap=0;
    }
    bool SlideReady() const { return drift && !directExit && returning && goodSlide>.075 && slideTime>.14 && std::abs(slip)<.20 && qualified; }
    bool WaitingForGas() const { return !gasDown && (liftedInSlide || window>0); }

    void Step(double dt, double inputSteer, bool throttle, bool brake, bool shift,
              bool boost, double roadHeading, double curvature, double slope,
              bool freeDrive=false, double frontBump=0, double backBump=0, bool hand=false, double offset=0.)
    {
        if (!(dt>0.0)) return;
        miniImpulse=0.;
        if (!started && speed==0 && heading==0 && yaw==0) heading=yaw=roadHeading;
        started=true;
        if (suspension<0 || suspension>2) suspension=1;
        const Setup& setup=profiles[suspension];
        const double v=speed, turn=Clip(inputSteer,-1,1);
        const double relative=std::remainder(heading-roadHeading,2*PiValue);
        const auto& tuneData=Tune();
        const auto aidData=FDrivingAssist::For(aid);
        impactCooldown=Hi(0.,impactCooldown-dt);
        if(!impactCooldown)impact=None;
        const bool handTap=hand&&!handDown;
        handDown=hand;
        const bool brakeTap=brake&&!brakeDown;
        brakeDown=brake;
        const bool oppositeFlick=turn*preload<-.36&&flickWindow>0;
        if(turn*preload<0)preload=0.;
        preload=Damp(preload,turn,turn==0?5.:12.,dt);
        flickWindow=std::abs(turn)>.45&&held<.28?.21:Hi(0.,flickWindow-dt);
        Begin(dt,boost,reverse||brake||wipeout>0,*this);
        entryLock=Hi(0.,entryLock-dt);
        const double bend=std::abs(curvature);
        const bool aligned=std::abs(relative)<.42&&std::abs(offset)<6.8;
        const bool clean=!reverse&&impactCooldown<=0&&!brake&&!hand&&wipeout<=0;
        const bool onLine=aligned&&bend>.00055&&(turn*curvature>0||
            (drift&&turn==0&&slideDir*curvature>0&&spin*curvature>0));
        const bool openPad=freeDrive&&bend==0;
        if(turn==0||turn*spin<=0)padSweep=0;
        else padSweep+=std::abs(spin)*dt;
        const bool corner=onLine||(openPad&&padSweep>.16&&turn!=0);
        mini=Hi(0,mini-dt);
        tap=!reverse&&shift&&!shiftDown ? .135 : Hi(0,tap-dt);
        if (!throttle) ReleaseThrottle();
        throttleTap=throttle&&!gasDown ? .168 : Hi(0,throttleTap-dt);
        shiftDown=shift;
        gasDown=throttle;
        window=Hi(0,window-dt);
        comboTime=Hi(0,comboTime-dt);
        if (comboTime==0) chain=0;
        if (window==0) tokens=0;
        const bool weightEntry=(oppositeFlick&&turn*lateralAccel<-.85&&v>15&&v<61&&bend<.009&&turn*curvature>=0)||
            (brakeTap&&v>13&&std::abs(rack)>.008&&bend<.011);
        if (!reverse && (tap>0||handTap||weightEntry) && tuneData.angle>0 &&
            std::abs(turn)>.45 && v>9 && !drift && entryLock==0 && wipeout==0) {
            entryForce=handTap?1.:tap>0?.83:.52;
            qualified=false;
            sweep=0;
            tap=0;
            drift=true;
            slideDir=turn>0 ? 1 : -1;
            returning=liftedInSlide=directExit=false;
            rearSlip=slip;
            goodSlide=slideTime=coastSlide=0;
            speed*=.989;
        }

        const bool sliding=drift;
        catchTime=Hi(0,catchTime-dt);
        held=turn!=0 && turn==lastDir ? held+dt : 0;
        lastDir=turn;
        const double pace=Clip((v-23)/60,0,1);
        // The rack holds wheel angle, not yaw rate. At parking speeds the
        // wheel can turn at rest, but the chassis only turns when rolling.
        const double slow=Clip((18.-v)/10.,0,1);
        const double ease=Clip((held-.028)/(.19+.25*pace),0,1);
        const double rate=Lo(1,v/8)*setup.grip;
        const double light=10.7*rate/Hi(31,v);
        const double full=rate*Lo(1.16,71/Hi(1,v));
        const double moving=std::atan(wheelbase*tuneData.rack*(light+(full-light)*ease*ease)/Hi(1,v));
        const double parking=.52*(.52+.48*ease);
        const double command=turn*(moving+(parking-moving)*slow);
        rack=Damp(rack,command,turn==0 ? 1.95*setup.response :
            turn*rack<0 ? 18. : 20-1.5*pace,dt);
        steer=Damp(steer,sliding ? turn*DriftSteer : rack/MaxWheelAngle,sliding ? 9 : 26,dt);
        double yawCommand=SignedSpeed()*std::tan(rack)/wheelbase;
        const double demand=v*yawCommand;
        axles.Solve(*this,accel,lateralAccel,demand,brake?16.5:throttle?wheelDrive:0.,brake,hand,setup.grip);
        const double push=axles.push+(entryLock>0?.26:0.);
        yawCommand*=1.-Clip(push*.67,0.,.77)+.18*axles.loose*(1.-aidData.stability);
        // Reserve part of the earned charge for a clean tangent exit.
        // A wall, a spin, changing direction or leaving the line forfeits it.
        const double sharp=Clip((bend-.005)/.005,0.,1.);
        if(!clean||!aligned||exitSign*curvature<0||v<15.)exitCredit=0.;
        if(exitCredit>0&&bend<.00055){
            if(throttle&&!sliding&&std::abs(relative)<.14&&std::abs(spin)<.32)
                Collect(exitCredit,false,*this);
            exitCredit=0.;
        }
        auto earn=[&](double units){
            const double reserve=openPad?0.:Lo(units*.15,.08-exitCredit);
            exitSign=curvature;
            exitCredit+=reserve;
            Collect(units-reserve,sliding,*this);
        };
        if(!sliding&&throttle&&clean&&v>22&&corner&&std::abs(spin)>.065&&
           std::abs(spin)*v>3.5&&spin*turn>0&&std::abs(slip)<.09&&std::abs(steer)<.8){
            const double quality=openPad?.65:1.-.55*Clip(std::abs(relative)/.42,0.,1.);
            const double line=1.-sharp*(tune<2?.36:.82);
            earn(dt*.29*quality*tuneData.gripGain*Clip(v/48.,.55,1.)*line);
        }
        const bool lateCounter=sliding&&turn*slideDir<0&&std::abs(slip)>.53&&v>29;
        if(lateCounter&&!returning){
            const double excess=Clip((std::abs(slip)-.53)/.24,0.,1.)*Clip((slideTime-.38)/.48,0.,1.);
            overload+=(.31+.53*excess)*(1.-aidData.counter);
        }
        const double abuse=hand&&v>19&&turn!=0?1.:v>27&&axles.loose>.56&&turn!=0?.62:0.;
        overload=Clip(overload+dt*(abuse>0?abuse:-1.6),0.,2.);
        if(wipeout==0&&!reverse&&aid!=0&&overload>(aid==2?.42:1.12)+.24*tuneData.stability){
            spinSign=spin>=0?1.:-1.;
            wipeout=1.22;overload=0;
            if(drift)EndSlide(false);
            tokens=0;mini=window=exitCredit=0;
        }
        if(wipeout>0){
            wipeout=Hi(0.,wipeout-dt);
            spin=Damp(spin,spinSign*3.9,8.,dt);
            heading+=spin*dt;
            slip=Damp(slip,spinSign*.74,7.,dt);
            speed=Hi(0.,v-dt*(brake?25.:13.));
            yaw=heading+slip;
            Ride(dt,v,relative+slip,setup,frontBump,backBump);
            travel+=SignedSpeed()*dt;
            return;
        }
        if (sliding) {
            slideTime+=dt;
            const bool opposite=turn*slideDir<-.1, inside=turn*slideDir>.1;
            sweep+=dt*spin*slideDir;
            if((opposite&&slideTime>.06)||(!hand&&!shift&&!inside&&slideTime>.16)||
               (tune==1&&slideTime>.43))returning=true;
            coastSlide=throttle && (shift||inside) ? 0 : coastSlide+dt;
            if (returning) {
                const double recovery=opposite ? 7.6+6.5*aidData.counter : directExit ? 9.6 : 7.9;
                slip=Damp(slip,0,recovery,dt);
                rearSlip=Damp(rearSlip,0,recovery,dt);
                yawCommand=directExit && !opposite ? .26*rate*turn : rate*(.26*steer/DriftSteer-slideDir*.09);
            } else {
                const double relax=Clip((coastSlide-.98)/.68,0,1);
                const double lock=Clip(slideDir*steer/DriftSteer,0,1);
                // Build rear slip progressively even when Shift is pressed
                // partway through a turn. Keep full-angle drifts unchanged.
                const double t=Clip(slideTime/.20,0,1);
                const double entry=.38+.62*t*t*(3-2*t);
                const double power=throttle?.78+.29*(1.-FrontTorque()):.57;
                const double target=slideDir*tuneData.angle*Clip((hand?1.:shift?.59:.43)
                    +lock*.34+(entryForce-.83)*.52+.16*axles.loose-.08*aidData.stability,.18,1.18)
                    *power*(1-.92*relax);
                const double gripRate=inside ? 6.3 : 4.5;
                // Rear tyres break traction before the body has rotated.
                // Use tyre slip for mini boosts so quick counters still work.
                rearSlip=Damp(rearSlip,target,gripRate,dt);
                slip=Damp(slip,target*entry,gripRate,dt);
                const double tight=(.70+.29*Clip(slideTime/.6,0,1))*(.65+.51*entryForce);
                const double yawRate=((shift ? .207 : .137)+lock*tight)*(1.-.54*axles.push);
                // Steering into the slide tightens the line. The neutral
                // rack carries the car around a wider arc without snapping.
                yawCommand=slideDir*rate*yawRate*(1-.78*relax);
            }
            if (std::abs(rearSlip)>.135) {
                const double gain=Lo(1,std::abs(rearSlip)/.4);
                goodSlide+=gain*dt;
                if(clean&&corner&&!returning&&slideDir*turn>=0&&slideTime>.19&&sweep>.045&&
                    (openPad?sweep>.32:slideDir*curvature>0)){
                    qualified=true;
                    const double quality=Clip(1.-std::abs(std::abs(slip)-.49)*1.31,.32,1.);
                    const double arc=openPad?1.:Clip(bend/.005,.35,1.)*(1.+.32*sharp);
                    earn(dt*gain*quality*Lo(.66,v*.013)*(.55+.45*Clip(slideTime/.74,0.,1.))*arc);
                }
            }
            if ((brake&&slideTime>.145)||v<7||(!returning && coastSlide>=1.65)) EndSlide(false);
            else {
                // A tap used to hold angle must not be paid again on recovery.
                if(liftedInSlide&&throttleTap>0&&!SlideReady()){
                    liftedInSlide=false;throttleTap=0.;
                }
                if (clean && liftedInSlide && throttleTap>0 && SlideReady()) {
                    FireMini();
                    returning=directExit=true;
                }
                if (returning && std::abs(rearSlip)<.122) EndSlide(true);
            }
        } else {
            const double rearStep=turn*axles.loose*(1.-aidData.stability)*(.29-.16*tuneData.stability);
            slip=Damp(slip,rearStep,12.,dt);
        }
        if (tokens>0 && throttleTap>0 && clean && !drift) {
            if (--tokens==0) window=0;
            FireMini();
        }
        const double response=setup.response*(2920./inertia)*(sliding ? .79 : turn==0 ? 1.85 : 1.54);
        const double yawStep=Damp(spin,yawCommand,response,dt)-spin;
        const double limit=(sliding ? 4.4 : turn==0 ? 7.4 : 5.65)*setup.grip*dt;
        spin+=Clip(yawStep,-limit,limit);
        if(!sliding){
            const double lock=Lo(v*.205,setup.grip*Lo(1.75,71./Hi(1.,v)));
            spin=Clip(spin,-lock,lock);
        }

        // The policy is independent of race type. Only a marked bend
        // supplies a tangent for course guidance. Straight lines get none.
        const double straight=1-Clip(std::abs(curvature)*920,0,1);
        const double error=std::remainder(relative,PiValue);
        const bool settling=turn==0 || turn*error<0;
        const double decay=(sliding ? (returning ? 3.85 : 1.62) :
            2.75+straight*(settling ? 4.65+pace*1.3 : .85+pace*.49))+(catchTime>0 ? 1.48 : 0);
        const double assist=aidData.guide*Clip((v-10)/12,0,1)*Clip((1.5-std::abs(error))/.55,0,1)
            *Clip(bend*1200.,0.,1.);
        const double roadRate=curvature*SignedSpeed()*std::cos(relative);
        const double guided=Damp(error,(spin-roadRate)/decay,decay,dt)-error+roadRate*dt;
        const double delta=spin*dt+(guided-spin*dt)*assist;
        heading+=delta;
        const double driftLoss=sliding ? std::abs(slip)*(5.5+v*.165)*(1-.40*Clip((slideTime-.28)/.28,0,1)) : 0;
        const double lateralLoad=std::abs(spin)*v;
        const double scrub=lateralLoad*.045+Hi(0,lateralLoad-24)*(sliding ? .097 : .30);
        Drive(dt,throttle,brake,slope,driftLoss+scrub+(hand?8.3:0.));
        tyreAngle=Damp(tyreAngle,sliding ? 0 : std::tanh(spin*v/43)*.0105,turn!=0 ? 12 : 20,dt);
        yaw=heading+slip+tyreAngle;
        Ride(dt,v,relative+delta+slip+tyreAngle,setup,frontBump,backBump);
        travel+=SignedSpeed()*dt;
    }

private:
    static constexpr double PiValue=3.14159265358979323846;
    static constexpr double MaxWheelDegrees=30., MaxWheelAngle=MaxWheelDegrees*PiValue/180.;
    static constexpr double DriftSteer=17./MaxWheelDegrees;
    static constexpr double TopSpeed=290.0/3.6, NitroSpeed=60.0/3.6;
    static constexpr double ratios[8]={5,3.2,2.143,1.72,1.313,1,.823,.64};
    struct Setup { double omega, damping, lean, squat, grip, response; };
    static constexpr Setup profiles[3]={
        {10.3,.59,.059,.041,.93,7.1}, {13.8,.70,.041,.031,1,8.8}, {18.5,.79,.022,.019,1.035,10.8}
    };
    bool handDown=false,brakeDown=false,qualified=false,cutPower=false;
    double padSweep=0,governor=0,exitCredit=0,exitSign=0;
    double wheelDrive=0,entryForce=0,preload=0,flickWindow=0,entryLock=0,sweep=0,overload=0,spinSign=1;
    double reverseWait=0, shiftTime=0, tyreAngle=0, rack=0, held=0, lastDir=0, tap=0, throttleTap=0;
    double comboTime=0, catchTime=0, goodSlide=0, slideTime=0, coastSlide=0, slideDir=0, rearSlip=0;
    double heights[4]={}, velocities[4]={}, accel=0, lateralAccel=0;
    int tokens=0;
    bool started=false, gasDown=false, shiftDown=false, returning=false, gearSet=false;
    bool liftedInSlide=false, directExit=false;
    static double Hi(double x,double y) { return x>y ? x : y; }
    static double Lo(double x,double y) { return x<y ? x : y; }
    static double Clip(double x,double low,double high) { return x<low ? low : x>high ? high : x; }
    static double Damp(double a,double b,double rate,double dt) { return a+(b-a)*(1-std::exp(-rate*dt)); }
    void FireMini()
    {
        throttleTap=0;
        ++chain;
        comboTime=1.68;
        mini=Lo(.96,mini+.48);
        miniImpulse=Clip(TopSpeed+NitroSpeed*(nitro>0 ? 1 : .43)-speed,0.,3.2);
        speed+=miniImpulse;
    }
    void EndSlide(bool ok)
    {
        if (ok && SlideReady()) {
            if (tokens<2) ++tokens;
            window=.86;
        }
        Settle();
        entryLock=.11+.22*std::abs(slip)+.13*std::abs(lateralAccel)/32.+.06*Clip(speed/75.,0.,1.);
        drift=returning=liftedInSlide=directExit=false;
        goodSlide=slideDir=slideTime=coastSlide=held=0;
        catchTime=.22;
    }
    void Drive(double dt,bool throttle,bool brake,double slope,double drag)
    {
        const double v=speed, boostLevel=nitro>0 ? 1 : mini>0 ? .43 : 0;
        const double top=reverse ? 9. : TopSpeed+boostLevel*NitroSpeed;
        const double revs=v*3.154*30/(PiValue*.335);
        const int before=gear;
        shiftTime=Hi(0,shiftTime-dt);
        if (shiftTime==0) {
            while (gear<8 && revs*ratios[gear-1]>7070) ++gear;
            while (gear>1 && revs*ratios[gear-2]<6080) --gear;
            if (gearSet && before!=gear) shiftTime=gear>before ? .097 : .064;
            gearSet=true;
        }
        const double ratio=ratios[gear-1];
        const double engineSpeed=Clip(revs*ratio,throttle ? 2720 : 890,7250);
        rpm=Damp(rpm,engineSpeed,22,dt);
        const double torqueNm=Lo(650,375000*30/(PiValue*engineSpeed))*(1-.048*Clip((engineSpeed-6250)/820,0,1));
        const double thrust=torqueNm*ratio*3.154*.895/.335;
        wheelDrive=reverse ? 4.8 : Lo(7.91,thrust/(mass*1.028))*(shiftTime>0 ? .23 : 1);
        const double drive=wheelDrive*axles.traction;
        const double resist=.5*1.225*(.34*2.29)*v*v/mass+.013*9.81+9.81*std::sin(slope);
        // Hysteretic governor: coast across a 0.68 km/h band, then
        // restore wheel torque. Both the HUD and time trials use real speed.
        if(reverse||brake||!throttle||v<=top-.68/3.6)cutPower=false;
        else if(v>=top-1.e-8)cutPower=true;
        if(cutPower)governor=1.;
        else if(v<top-1.||!throttle||brake)governor=0.;
        else governor=Hi(0.,governor-dt/.37);
        const double powered=drive+boostLevel*10.6*(nitro>0?flow:1.);
        const double limited=Lo(powered,Hi(0.,resist)+(1.-governor)*.84);
        const double brakeForce=absOn?16.5:15.8-3.5*axles.push;
        double a=(brake ? -brakeForce : throttle ? (cutPower?0.:governor>0?limited:powered) : -1.1-.016*v)-resist;
        if (v>top) a=Lo(a,-Lo(17,(v-top)*1.28+1.45));
        speed=Clip(v+(a-drag)*dt,0,Lo(100,Hi(top,v)));
        braking=brake||a<-8.5;
    }
    void Ride(double dt,double priorSpeed,double relativeYaw,const Setup& setup,double frontBump,double backBump)
    {
        accel=Damp(accel,Clip((reverse?-1:1)*(speed-priorSpeed)/dt,-42,29),14,dt);
        lateralAccel=Damp(lateralAccel,spin*SignedSpeed(),15,dt);
        const double lean=std::tanh(lateralAccel/33)*setup.lean;
        const double squat=std::tanh(accel/18)*setup.squat;
        const double load=Clip(speed/77,0,1.2);
        const double cs=std::cos(relativeYaw), sn=std::sin(relativeYaw);
        for (int j=0;j<4;++j) {
            const double side=j%2 ? 1 : -1, front=j<2 ? 1 : -1;
            const double pos=travel+1.37*front*cs-side*.82*sn;
            const double lateral=side*.82*cs+front*1.37*sn;
            const double joint=std::sin(pos*.23+.06*lateral)*std::sin(pos*.091);
            const double patch=load*(.008*joint+.003*std::sin(pos*.871+.24*lateral));
            const double target=patch+(front>0?frontBump:backBump)+side*.83*lean+front*1.36*squat-.006*load;
            const double w=setup.omega;
            velocities[j]+=(w*w*(target-heights[j])-2*w*setup.damping*velocities[j])*dt;
            heights[j]=Clip(heights[j]+velocities[j]*dt,-.09,.091);
        }
        heave=.25*(heights[0]+heights[1]+heights[2]+heights[3]);
        roll=(heights[1]+heights[3]-heights[0]-heights[2])/3.32;
        pitch=(heights[0]+heights[1]-heights[2]-heights[3])/5.44;
    }
};
