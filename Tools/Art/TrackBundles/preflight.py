"""Read-only complete-route source preflight; does not imply Unreal verification."""
import hashlib,json,math,re
from pathlib import Path
REPO=Path(__file__).resolve().parents[3]
COURSES={1:("Sanya",12000,"73375170908780079d30b049ad3c621f81a0e76401ee823f30e48ea07c7f0501"),2:("Miaofeng",9600,"c83a281689815707d27cd0c5e5a69840d0507f3524e5d78c9850ba3e35238535")}
NAME=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,127}\Z")
HASH=re.compile(r"[0-9a-f]{64}\Z")
def require(b,msg):
    if not b:raise ValueError(msg)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
    return h.hexdigest()
def locked(root,file,digest,suffixes=None):
    require(isinstance(file,str) and isinstance(digest,str) and HASH.fullmatch(digest),"missing/invalid file hash: "+str(file))
    p=(root/file).resolve()
    require(p.is_relative_to(root) and p.is_file() and not Path(file).is_absolute(),"escaping/missing file: "+file)
    require(not suffixes or p.suffix.lower() in suffixes,"wrong file type: "+file)
    require(sha(p)==digest,"hash mismatch: "+file);return p
def vector(v,n,limit=50000):
    return isinstance(v,list) and len(v)==n and all(type(x) in (int,float) and math.isfinite(x) and abs(x)<=limit for x in v)
def token(s):return isinstance(s,str) and NAME.fullmatch(s)
def bounds(x):
    return isinstance(x,list) and len(x)==2 and all(vector(y,3) for y in x) and all(a<=b for a,b in zip(*x)) and any(a<b for a,b in zip(*x))
def num(x,lo,hi):return type(x) in (int,float) and math.isfinite(x) and lo<=x<=hi
def validate(manifest,repo=REPO):
    path=Path(manifest).resolve();root=path.parent;m=json.loads(path.read_text(encoding='utf-8'));course=m.get('course_id')
    require(type(course) is int and course in COURSES,"unsupported course: Zhongguancun reference gate closed")
    name,length,route_hash=COURSES[course]
    route=Path(repo)/'Tools'/'Art'/name/'route'/(name.lower()+'.csv')
    require(route.is_file() and sha(route)==route_hash,"repository route changed; re-author")
    require(m.get('schema_version')==1 and m.get('purpose')=='full_route_visual_candidate',"wrong schema/purpose")
    require(m.get('route_length_m')==length and m.get('coverage_m')==[0,length] and m.get('source_route_sha256')==route_hash,"route identity/coverage mismatch")
    cal=m.get('axis_calibration',{})
    require(bounds(cal.get('bounds_m')) and len(set(cal['bounds_m'][0]))==3 and len(set(cal['bounds_m'][1]))==3,"missing asymmetric axis calibration")
    locked(root,cal.get('file'),cal.get('sha256'),{'.fbx'})
    r=m.get('verification',{});v=locked(root,r.get('file'),r.get('sha256'),{'.json'})
    require(isinstance(json.loads(v.read_text()),(dict,list)),"invalid authoring receipt")
    # Optional exact authoring fixture evidence only, not UE light intensity.
    lights=m.get('fixture_lights')
    if lights is not None:
        require(isinstance(lights,dict) and type(lights.get('count')) is int and lights['count']>=0,'invalid fixture light receipt')
        p=locked(root,lights.get('file'),lights.get('sha256'),{'.json'})
        raw=json.loads(p.read_text(encoding='utf-8'))
        fixtures=raw if isinstance(raw,list) else raw.get('fixtures')
        require(isinstance(fixtures,list) and len(fixtures)==lights['count'],'fixture light count mismatch')

    recipes=m.get('material_recipes');textures=m.get('texture_sha256')
    require(isinstance(recipes,dict) and recipes and isinstance(textures,dict),"missing recipes/texture locks")
    supplemental=m.get('source_texture_sha256',{})
    require(isinstance(supplemental,dict),'invalid supplemental source texture lock')
    used=set();roles={'Diffuse','nor_gl','nor_dx','arm','rough','metal','alpha','ao'}
    def maps_ok(mp,key):
        require(isinstance(mp,dict) and set(mp)<=roles and (not mp or 'Diffuse' in mp),"invalid maps "+key)
        for f in mp.values():require(isinstance(f,str) and f in textures,"unlocked texture "+str(f));used.add(f)
    for k,r in recipes.items():
        require(token(k) and isinstance(r,dict),"bad recipe name "+str(k))
        require(vector(r.get('base_color_linear'),3,1) and all(x>=0 for x in r['base_color_linear']) and num(r.get('roughness'),0,1) and num(r.get('metallic'),0,1) and r.get('mode') in {'opaque','masked','translucent'},"bad recipe "+k)
        mp=r.get('maps',{});maps_ok(mp,k)
        if r['mode']=='masked':require('alpha' in mp,"masked recipe lacks alpha "+k)
        if r['mode']=='translucent':require(num(r.get('opacity'),.001,.999),"bad opacity "+k)
        wear=r.get('road_wear',{})
        if wear:
            f=wear.get('mask_RGB')
            require(isinstance(f,str) and f in textures,'unlocked road wear mask '+k)
            require(num(wear.get('uv_u_offset'),-1000,1000) and num(wear.get('uv_u_divisor'),.001,1000) and num(wear.get('uv_v_divisor'),.001,10000),'invalid road wear projection '+k)
            used.add(f)
        all_images=r.get('all_source_images',{})
        require(isinstance(all_images,dict) and all(f in textures or f in supplemental for f in all_images.values()),'unlocked supplemental source image '+k)
        layers=r.get('terrain_layers',{})
        if layers:
            require(isinstance(layers,dict),"bad terrain layers "+k)
            for n in ('rocky','rock_face'):
                if n in layers:maps_ok(layers[n],k+'/'+n)
    require(used==set(textures),"unused or missing texture locks")
    require(not set(supplemental)&set(textures),'duplicate primary/supplemental texture locks')
    for f,h in {**textures,**supplemental}.items():locked(root,f,h,{'.png','.jpg','.jpeg','.tga','.exr'})
    assets=m.get('assets');require(isinstance(assets,list) and 0<len(assets)<=10000,"bad asset array")
    ids={};actual_slots=set()
    for a in assets:
        require(isinstance(a,dict) and token(a.get('asset_id')) and a['asset_id'] not in ids,"duplicate or invalid asset id")
        aid=a['asset_id'];kind=a.get('kind')
        require(kind in {'static','prototype'},"bad kind "+aid)
        require(vector(a.get('pivot_game_m'),3) and (kind!='prototype' or a['pivot_game_m']==[0,0,0]),"bad pivot "+aid)
        require(bounds(a.get('bounds_m')) and type(a.get('triangle_count')) is int and a['triangle_count']>0,"bad geometry "+aid)
        slots=a.get('slots')
        require(isinstance(slots,list) and slots and all(token(x) and x in recipes for x in slots) and len(set(slots))==len(slots),"bad slots "+aid)
        actual_slots.update(slots);locked(root,a.get('file'),a.get('sha256'),{'.fbx'});ids[aid]=kind
    require('static' in ids.values() and actual_slots==set(recipes),"missing static route or unused recipes")
    p=locked(root,m.get('instances_file'),m.get('instances_sha256'),{'.json'});rows=json.loads(p.read_text())
    require(isinstance(rows,list) and len(rows)<=1000000,"bad placement array")
    placed=set()
    for i,r in enumerate(rows):
        require(isinstance(r,dict),"invalid placement row")
        a=r.get('asset_id')
        require(ids.get(a)=='prototype',f"placement references no prototype {i}")
        require(vector(r.get('position_m'),3) and vector(r.get('scale'),3,100) and all(abs(x)>=.0001 for x in r['scale']),f"bad position or scale {i}")
        q=r.get('rotation_xyzw')
        require(vector(q,4,1.001) and abs(sum(x*x for x in q)-1)<=1e-4,f"bad quaternion {i}");placed.add(a)
    require(placed=={k for k,v in ids.items() if v=='prototype'},"unplaced prototype")
    return path,m,rows
if __name__=='__main__':
    import sys
    _,m,rows=validate(sys.argv[1]);print(f"Source preflight passed only: {m['course_id']} {len(m['assets'])} assets {len(rows)} instances")
