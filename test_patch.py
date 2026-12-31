"""Small deterministic tests of the exact patch and optional solver, against pinned upstream.
Synthetic fixture only: demonstrates CLI semantics, not physical scroll correctness.
"""
from pathlib import Path
import hashlib, importlib, json, os, shutil, subprocess, sys
import numpy as np
import tifffile
ROOT=Path.cwd()
sys.path.insert(0,str(ROOT))
orig=importlib.import_module('pristine.layerslip.volume')
fast=importlib.import_module('applied.layerslip.volume')
direct=importlib.import_module('pristine.layerslip.slip')
experiment=importlib.import_module('applied.layerslip.experimental_solver')
# Compare output values, missing requests, slot mutation and LRU state across borders, holes, and missing banks.
def one(fn,p,bank,slots,chunk,last,cap=None):
    used=np.full(len(bank),-1,dtype=np.int64)
    wanted=np.empty((len(bank) if cap is None else cap,3),np.int64)
    slots=slots.copy()
    q,n=fn(p,bank,slots,chunk,last,used,7,wanted)
    return q,n,slots,used,wanted[:n]
rng=np.random.default_rng(42); cases=0
for chunk,last in [(np.array([4,5,6]),np.array([6,8,10])),(np.array([1,1,1]),np.array([2,4,5])),(np.array([8,8,8]),np.array([7,7,7]))]:
    shape=tuple(last//chunk+1)
    slots=np.arange(np.prod(shape),dtype=np.int32).reshape(shape)
    bank=rng.integers(0,256,(slots.size,*chunk),dtype=np.uint8)
    p=np.vstack([rng.uniform(-1,last+2,(10000,3)),np.indices(tuple(last+1)).reshape(3,-1).T]).astype(np.float32)
    for miss in [False,True]:
        st=slots.copy()
        if miss: st.ravel()[::3]=orig.ABSENT
        a,b=[one(f,p,bank,st,chunk,last) for f in (orig.trilinear,fast.trilinear)]
        assert all(np.array_equal(x,y) for x,y in zip(a,b))
        cases+=len(p)
# Cache exhaustion error preserved (synthetic missing-slot state).
errors=[]
for fn in (orig.trilinear,fast.trilinear):
    try:
        one(fn,np.array([[0,0,0]],np.float32),np.zeros((1,2,2,2),np.uint8),np.array([[[-1]]],np.int32),np.array([2,2,2]),np.array([1,1,1]),cap=0)
    except ValueError as ex: errors.append(str(ex))
assert len(errors)==2 and errors[0]==errors[1]
# Solver fail-path test: deliberately force iterative solver to report nonconvergence.
r=np.random.default_rng(12)
a=np.arange(39); b=a+1; step=r.uniform(-2,2,39);w=r.uniform(.01,1,39);fixed=(np.arange(40)<4).astype(float)
expected=direct.integrate(a,b,step,w,fixed)
actual=experiment.integrate(a,b,step,w,fixed)
err=max(float(np.max(abs(x-y))) for x,y in zip(expected,actual))
assert err<1e-8,err
calls=[]
native_cg=experiment.cg
def fail(system,rhs,**kwargs):
    calls.append(1)
    return np.zeros_like(rhs),1
experiment.cg=fail
try: fallback=experiment.integrate(a,b,step,w,fixed)
finally: experiment.cg=native_cg
assert len(calls)==5 and all(np.array_equal(x,y) for x,y in zip(expected,fallback))
# Local synthetic Zarr and TIFXYZ, real entrypoint (no monkeypatch injection).
fixture=ROOT/'fixture'
if fixture.exists(): raise FileExistsError('use a fresh test directory')
fixture.mkdir()
pred=fixture/'prediction'/'0';pred.mkdir(parents=True)
shape=(192,128,128);chunk=(32,32,32)
(pred/'.zarray').write_text(json.dumps({'shape':shape,'chunks':chunk,'dtype':'|u1','fill_value':0,'order':'C','filters':None,'dimension_separator':'.','compressor':None,'zarr_format':2}))
z,y,x=np.indices(shape,dtype=np.float32)
phase=z-(96+0.03*(y-64)+0.01*(x-64))
dist=np.abs((phase+11)%22-11)
vol=np.rint(240*np.exp(-0.5*(dist/1.6)**2)).astype(np.uint8)
for iz in range(shape[0]//chunk[0]):
    for iy in range(shape[1]//chunk[1]):
        for ix in range(shape[2]//chunk[2]):
            v=vol[iz*32:(iz+1)*32,iy*32:(iy+1)*32,ix*32:(ix+1)*32]
            (pred/f'{iz}.{iy}.{ix}').write_bytes(v.tobytes())
yy,xx=np.meshgrid(np.arange(32,99,6),np.arange(32,99,6),indexing='ij')
zz=96+0.03*(yy-64)+0.01*(xx-64)+22/(1+np.exp(-(xx-70)/6))
q=np.stack([zz,yy,xx],axis=-1).astype(np.float32)
surface=fixture/'surface';surface.mkdir()
for i,k in enumerate('zyx'):tifffile.imwrite(surface/(k+'.tif'),q[...,i])
(surface/'meta.json').write_text(json.dumps({'scale':[1/6]*2,'format':'tifxyz','type':'seg','uuid':'synthetic','seed':q[2,2,::-1].tolist()}))
env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}
outs={}
for mode,key,extra in [('upstream','pristine',[]),('exact_patch','exact',[]),('optional_default','applied',[]),('optional_solver','applied',['--experimental-solver'])]:
    prog=ROOT/key/'fix_surface.py';out=fixture/mode;outs[mode]=out
    cmd=[sys.executable,str(prog),str(surface),str(out),'--prediction',str(pred.parent),'--cache-mb','32']+extra
    with open(f'cli-{mode}.log','w') as f:subprocess.run(cmd,check=True,env={**env,'NUMBA_CACHE_DIR':str(ROOT/('cache-'+mode))},stdout=f,stderr=subprocess.STDOUT)
base=outs['upstream'];reports={m:json.load(open(p/'report.json')) for m,p in outs.items()}
# Avoid claiming trivial blank/unknown geometry equivalence.
assert reports['upstream']['share_known']>.5 and reports['upstream']['share_slipped']>.1
assert reports['optional_solver']['solver']=='experimental-preconditioned-cg'
assert 'solver' not in reports['optional_default']
result={}
for m,p in outs.items():
    c={}
    for f in sorted(base.glob('*.tif')):
        a,b=tifffile.imread(f),tifffile.imread(p/f.name)
        assert np.array_equal(np.isnan(a),np.isnan(b))
        same=bool(np.array_equal(a,b,equal_nan=True)); finite=np.isfinite(a)&np.isfinite(b)
        diff=float(np.max(abs(a[finite].astype(float)-b[finite].astype(float)))) if finite.any() else 0
        c[f.name]={'exact':same,'max_absolute':diff}
        if m!='optional_solver' or f.name=='warning.tif':assert same,(m,f.name,diff)
        else: assert diff<=0.01,(m,f.name,diff)
    result[m]=c
print(json.dumps({'kernel_queries':cases,'cache_exhaustion_errors':errors,'synthetic_solver_max_abs':err,'forced_cg_failure_fallbacks':len(calls),'synthetic_cli_reports':reports,'cli_maps':result},indent=2))
