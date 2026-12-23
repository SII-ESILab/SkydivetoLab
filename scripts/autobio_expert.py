import os,sys,pathlib,time,json
p=pathlib.Path(sys.argv[1]).resolve();os.chdir(p);sys.path.insert(0,str(p))
from mani_thermal_cycler import ThermalCyclerManipulate
x=ThermalCyclerManipulate.Expert(ThermalCyclerManipulate.load());x.reset(17)
t=time.time();x.execute();print(json.dumps({'success':bool(x.check()),'wall_s':time.time()-t,'sim_s':x.data.time,'qpos':x.data.qpos[:3].tolist()}))
