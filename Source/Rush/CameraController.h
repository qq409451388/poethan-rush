#pragma once
#include "M4Dynamics.h"

struct FChaseLens {
    double angle,distance,fov,blur,periphery;
    static FChaseLens Evaluate(const FM4Dynamics& car,double axis,double boost,bool far,bool yard){
        const double f=std::clamp(car.speed/83.,0.,1.17);
        const double fast=f*f*(2.22-1.22*f);
        const double trim=yard?0.:.18*std::sin(car.heading-axis);
        return {car.heading-trim+.23*car.slip+(car.reverse?3.141592653589793:0.),
            (far?921.:658.)+fast*19.+boost*(54.+43.*fast),
            79.+17.*fast+4.5*boost,.008+.045*fast,std::clamp(fast*boost,0.,1.)};
    }
};
