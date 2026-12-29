"""No-engine fixture and negative tests of the source bundle integrity gate.
Dummy FBX bytes deliberately test hashes only, never claim real asset import."""
import copy,hashlib,json,tempfile,sys,zipfile,stat
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'Tools'/'Art'/'TrackBundles'))
from preflight import validate,COURSES,sha

def fixture(root):
    def write(name,value):
        p=root/name;p.write_bytes(value);return sha(p)
    fh=write('tile.fbx',b'fixture static not FBX')
    ph=write('tree.fbx',b'fixture prototype not FBX')
    ch=write('cal.fbx',b'fixture calibration not FBX')
    rh=write('receipt.json',b'{"fixture":true}')
    ins=[dict(asset_id='Tree',position_m=[950,45,0],rotation_xyzw=[0,0,0,1],scale=[1,1,1])]
    ih=write('instances.json',json.dumps(ins).encode())
    mat=dict(base_color_linear=[.2,.3,.4],roughness=.75,metallic=0,mode='opaque')
    a=dict(asset_id='RoadTile',file='tile.fbx',sha256=fh,kind='static',triangle_count=100,bounds_m=[[-10,0,0],[100,20,.1]],pivot_game_m=[0,0,0],slots=['Road'])
    t=dict(asset_id='Tree',file='tree.fbx',sha256=ph,kind='prototype',triangle_count=200,bounds_m=[[-1,-1,0],[1,1,4]],pivot_game_m=[0,0,0],slots=['TreeMat'])
    return dict(schema_version=1,course_id=1,purpose='full_route_visual_candidate',route_length_m=12000,coverage_m=[0,12000],source_route_sha256=COURSES[1][2],assets=[a,t],material_recipes={'Road':mat,'TreeMat':copy.deepcopy(mat)},texture_sha256={},instances_file='instances.json',instances_sha256=ih,axis_calibration={'file':'cal.fbx','sha256':ch,'bounds_m':[[.2,.4,.6],[1.1,2.3,3.7]]},verification={'file':'receipt.json','sha256':rh})

def main():
    with tempfile.TemporaryDirectory(prefix='trackbundle-preflight-') as td:
        root=Path(td);m=fixture(root);f=root/'manifest.json';count=0
        def run(x):f.write_text(json.dumps(x));return validate(f)
        def reject(label,change):
            nonlocal count
            v=copy.deepcopy(m);change(v)
            try:run(v)
            except (ValueError,KeyError,TypeError) as exc:print('PASS reject',label,':',str(exc));count+=1
            else:raise AssertionError("accepted invalid "+label)
        _,ok,rows=run(m);assert len(ok['assets'])==2 and len(rows)==1;print('PASS valid source-hash fixture (not UE)');count+=1
        reject('course 5 blocked',lambda a:a.update(course_id=5))
        reject('wrong 12 km coverage',lambda a:a.update(coverage_m=[0,11999]))
        reject('wrong route source',lambda a:a.update(source_route_sha256='0'*64))
        reject('stale asset hash',lambda a:a['assets'][0].update(sha256='0'*64))
        reject('wrong rotation quaternion instance lock',lambda a:a.update(instances_sha256='0'*64))
        reject('duplicate asset id',lambda a:a['assets'][1].update(asset_id='RoadTile'))
        reject('bad FBX path traversal',lambda a:a['assets'][0].update(file='../outside.fbx'))
        reject('unknown material slot',lambda a:a['assets'][0].update(slots=['Other']))
        reject('missing static road',lambda a:a['assets'][0].update(kind='prototype'))
        reject('bad pivot on prototype',lambda a:a['assets'][1].update(pivot_game_m=[1,0,0]))
        reject('missing axis calibration',lambda a:a.pop('axis_calibration'))
        reject('missing verification receipt',lambda a:a.pop('verification'))
        def rowschange(x,rows):
            p=root/'badinstances.json';p.write_text(json.dumps(rows));x.update(instances_file=p.name,instances_sha256=sha(p))
        reject('bad prototype rotation',lambda a:rowschange(a,[dict(asset_id='Tree',position_m=[0,0,0],rotation_xyzw=[0,0,0,.5],scale=[1,1,1])]))
        reject('zero scale',lambda a:rowschange(a,[dict(asset_id='Tree',position_m=[0,0,0],rotation_xyzw=[0,0,0,1],scale=[0,1,1])]))
        reject('instance references static mesh',lambda a:rowschange(a,[dict(asset_id='RoadTile',position_m=[0,0,0],rotation_xyzw=[0,0,0,1],scale=[1,1,1])]))
        reject('unplaced prototype',lambda a:rowschange(a,[]))
        reject('masked material missing alpha',lambda a:a['material_recipes']['Road'].update(mode='masked'))
        reject('unreferenced texture lock',lambda a:a['texture_sha256'].update({'x.png':'0'*64}))
        print(f'{count} manifest integrity checks passed; dummy FBX fixture does not test import.')
def zip_checks():
    import stage
    with tempfile.TemporaryDirectory(prefix='trackbundle-zip-') as td:
        root=Path(td);source=root/'fixture';source.mkdir()
        m=fixture(source);(source/'manifest.json').write_text(json.dumps(m))
        original=stage.REPO;stage.REPO=root/'ignored-project';stage.REPO.mkdir()
        try:
            good=root/'good.zip'
            with zipfile.ZipFile(good,'w') as z:
                for f in source.iterdir():z.write(f,'Bundle/'+f.name)
            mp,rec,rows=stage.prepare(good)
            assert mp.name=='manifest.json' and mp.is_file() and rec['course_id']==1 and len(rows)==1
            print('PASS direct ZIP source extraction (fixture only)')
            try:stage.prepare(good)
            except RuntimeError: print('PASS refuse overwrite')
            else:raise AssertionError('overwrote existing source')
            for name,flag in [('../../escape',False),('C:/escape',False),('symlink',True),('folder/../escape',False)]:
                bad=root/'unsafe.zip'
                with zipfile.ZipFile(bad,'w') as z:
                    if flag:
                        info=zipfile.ZipInfo(name);info.create_system=3;info.external_attr=(stat.S_IFLNK|0o777)<<16;z.writestr(info,'target')
                    else:z.writestr(name,'bad')
                try:stage.prepare(bad)
                except ValueError:print('PASS reject unsafe ZIP member',name)
                else:raise AssertionError('accepted unsafe member '+name)
            descriptor=root/'Rush.uproject';original_bytes=b'{"Plugins":[{"Name":"PythonScriptPlugin","Enabled":false}]}'
            descriptor.write_bytes(original_bytes)
            try:
                with stage.editor_plugins(descriptor):
                    assert all(x['Enabled'] for x in json.loads(descriptor.read_text())['Plugins'])
                    raise RuntimeError('fixture forced editor failure')
            except RuntimeError:pass
            assert descriptor.read_bytes()==original_bytes
            print('PASS restore exact project descriptor on forced editor failure')
        finally:stage.REPO=original
if __name__=='__main__':main();zip_checks()
