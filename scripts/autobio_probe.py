import os,sys,pathlib
p=pathlib.Path(sys.argv[1]).resolve();os.chdir(p);sys.path.insert(0,str(p))
import mujoco
from mani_thermal_cycler import ThermalCyclerManipulate
x=ThermalCyclerManipulate(ThermalCyclerManipulate.load());print(x.reset(17));print('model',x.model.nq,x.model.nu,'check',x.check())
r=mujoco.Renderer(x.model,height=480,width=640);r.update_scene(x.data,camera='table_cam_left')
from PIL import Image
Image.fromarray(r.render()).save('/tmp/skydive-autobio-native.png');r.close();print('rendered')
