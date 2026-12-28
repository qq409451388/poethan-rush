"""Pure offline sky-state checks. This does not test Unreal or rendered continuity."""
from pathlib import Path
import math,sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'Tools/Art'))
from environment_state import state
for lat in (18.3,40.):
 assert state(0,lat)==state(24,lat)==state(-24,lat)
 assert state(12,lat)['daylight']>.95 and state(0,lat)['daylight']<.05
 for rain,snow in ((0.,0.),(.8,0.),(0.,.8),(.8,.8)):
  frames=[state(i/60,lat,rain=rain,snow=snow) for i in range(1441)]
  assert max(abs(a['lamps']-b['lamps']) for a,b in zip(frames,frames[1:]))<.04
  assert max(abs(a['sun_energy']-b['sun_energy']) for a,b in zip(frames,frames[1:]))<.08
  for f in frames:
   assert 0<=f['rain']+f['snow']<=1 and 0<=f['daylight']<=1 and 0<=f['lamps']<=1
   assert abs(sum(x*x for x in f['sun_direction'])-1)<1e-12
try: state(float('nan'),40)
except ValueError:pass
else:raise AssertionError('nonfinite input accepted')
print('1441 minute samples x 2 latitudes x 4 weather states; wrap, continuity, precipitation bounds passed')
