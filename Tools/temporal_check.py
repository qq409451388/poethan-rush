"""Quantify the repeated exhaust silhouette only on the two locked chase poses."""
import json
from pathlib import Path
import sys
from PIL import Image
from environment import digest

def compare(folder,reference,candidate):
    def load(run):
        return json.loads((folder/'logs'/(run+'.json')).read_text())
    old,new=load(reference),load(candidate)
    assert old['diagnostic']=='unclamped' and not new['diagnostic']
    for k in ('version','source','binary','configContent','quality','scale','resolution'):
        assert old[k]==new[k],k
    result={}
    for frame in (203,249):
        name='drive-'+str(frame)
        before,after=[r['shots'][name] for r in (old,new)]
        assert before['metadata']==after['metadata']
        rows=[]
        for run,entry in [(reference,before),(candidate,after)]:
            path=folder/'screenshots'/run/(name+'.png')
            assert digest(path)==entry['sha256']
            with Image.open(path) as im:
                assert im.size==(1600,900)
                pixels=im.convert('L')
            # Fixed 190 px strip. Average in X to suppress aggregate texture.
            trace=[sum(pixels.getpixel((x,y)) for x in range(705,895))/190 for y in range(740,766)]
            step=max(abs(a-b) for a,b in zip(trace,trace[4:]))
            rows.append(dict(run=run,peak4px=round(step,3),trace=trace))
        result[name]=rows
        print(name,rows[0]['peak4px'],rows[1]['peak4px'])
    with (folder/'temporal.json').open('x') as stream:json.dump(result,stream,indent=2)

if __name__=='__main__':compare(Path(sys.argv[1]),sys.argv[2],sys.argv[3])
