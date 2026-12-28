"""Pure continuous time/weather evaluation for offline asset previews.
Not Unreal gameplay, meteorological forecast or geographic solar ephemeris.
"""
from math import sin,cos,asin,radians,atan2,pi,isfinite
def clamp(x,a=0.,b=1.):return max(a,min(b,x))
def smooth(a,b,x):
 t=clamp((x-a)/(b-a));return t*t*(3-2*t)
def state(hour,latitude,declination=10.,rain=0.,snow=0.):
 if not all(isfinite(x) for x in (hour,latitude,declination,rain,snow)):raise ValueError('nonfinite environmental input')
 if not -75<=latitude<=75 or not -23.5<=declination<=23.5:raise ValueError('unsupported approximate preview angle')
 hour=hour%24.;h=(hour-12.)*pi/12.;lat=radians(latitude);dec=radians(declination)
 east=-cos(dec)*sin(h);north=cos(lat)*sin(dec)-sin(lat)*cos(dec)*cos(h);up=sin(lat)*sin(dec)+cos(lat)*cos(dec)*cos(h)
 elevation=asin(clamp(up,-1,1));azimuth=atan2(east,north);day=smooth(radians(-7),radians(12),elevation)
 rain=clamp(rain);snow=clamp(snow,0.,1-rain);cloud=rain+snow
 # Continuous scene preview intensities, not radiometric calibration.
 lamp=1-smooth(.10,.92,day*(1-.48*cloud))
 solar=day*(.18+2.65*smooth(0.,.7,up))*(1-.81*cloud)
 return dict(hour=hour,sun_direction=(east,north,up),elevation_rad=elevation,azimuth_rad=azimuth,daylight=day,cloud=cloud,rain=rain,snow=snow,lamps=lamp,sun_energy=solar,ambient_gain=.38+.24*cloud,moon_energy=.09*(1-day)*(1-.65*cloud))
