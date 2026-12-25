#pragma once
#include <algorithm>
#include <deque>

// Keep physical keys separate until each 120 Hz boundary. A tap entirely
// between boundaries is delivered for one step. Releasing one of two held
// throttle keys must not create a fictitious mini-boost.
class FDrivingInput
{
public:
    enum EKey { W, Up, S, Down, A, Left, D, Right, LShift, RShift, C, LCtrl, RCtrl, Space, Count };
    struct FSample {double Turn;bool Gas,Brake,Shift,Boost,Lift,Hand;};
    void Push(double At,int Key,bool DownNow)
    {
        if(Key<0||Key>=Count)return;
        const unsigned Bit=1u<<Key;
        if(bool(Live&Bit)==DownNow)return;
        Live=DownNow?Live|Bit:Live&~Bit;
        if(!Queue.empty())At=std::max(At,Queue.back().At);
        Queue.push_back({At,Live});
    }
    bool StartRequested()const
    {
        if(Live&Pedals)return true;
        for(const auto& Edge:Queue)if(Edge.State&Pedals)return true;
        return false;
    }
    void Sync(){Held=Live;Queue.clear();}
    void Flush(){Live=0;Sync();}
    FSample Read(double Through)
    {
        unsigned Pressed=0;
        bool Lift=false;
        while(!Queue.empty()&&Queue.front().At<=Through+1e-9){
            const unsigned State=Queue.front().State;
            Lift|=(Held&GasKeys)&&!(State&GasKeys);
            Pressed|=State&~Held;
            Held=State;
            Queue.pop_front();
        }
        const unsigned Bits=Held|Pressed;
        const double Turn=int((Bits&RightKeys)!=0)-int((Bits&LeftKeys)!=0);
        return {Turn,bool(Bits&GasKeys),bool(Bits&BrakeKeys),bool(Bits&ShiftKeys),bool(Bits&BoostKeys),Lift,bool(Bits&(1u<<Space))};
    }
private:
    static constexpr unsigned GasKeys=(1u<<W)|(1u<<Up);
    static constexpr unsigned BrakeKeys=(1u<<S)|(1u<<Down);
    static constexpr unsigned LeftKeys=(1u<<A)|(1u<<Left);
    static constexpr unsigned RightKeys=(1u<<D)|(1u<<Right);
    static constexpr unsigned ShiftKeys=(1u<<LShift)|(1u<<RShift);
    static constexpr unsigned BoostKeys=(1u<<C)|(1u<<LCtrl)|(1u<<RCtrl);
    static constexpr unsigned Pedals=GasKeys|BrakeKeys;
    struct FEvent {double At;unsigned State;};
    std::deque<FEvent> Queue;
    unsigned Live=0,Held=0;
};
