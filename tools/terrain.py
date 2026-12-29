"""Render a shaded bathymetric basemap from a numeric GMT grid. Optional build tool.
Requires netCDF4, numpy and Pillow. Example: python tools/terrain.py earth_relief_10m_p.grd
"""
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from netCDF4 import Dataset

def terrain(src,out):
    with Dataset(src)as g:
        assert float(g['lat'][0])< -89 and float(g['lon'][0])< -179
        z=np.array(g['z'][:],dtype='float32')[::-1]
    steps=np.array([-10600,-7600,-5400,-3800,-2300,-850,-140,-1,0,300,1000,2100,4100,6500])
    rgb=np.array([[6,20,32],[7,26,40],[9,36,52],[13,44,60],[16,51,65],[25,62,73],[35,75,85],[50,89,94],[60,96,95],[65,101,99],[73,108,103],[91,120,109],[113,134,120],[146,151,128]])
    colors=np.stack([np.interp(z,steps,rgb[:,k])for k in range(3)],axis=-1)
    y,x=np.gradient(z)
    small=(x*-.83-y*.7)/(np.where(z>=0,320,495))
    large=(np.roll(z,2,axis=1)-np.roll(z,-2,axis=1)+np.roll(z,2,axis=0)-np.roll(z,-2,axis=0))/3100
    mult=1+np.tanh(small)*.42+np.tanh(large)*.22
    shore=(z>=0)&((np.roll(z,1,axis=1)<0)|(np.roll(z,1,axis=0)<0))
    img=colors*mult[:,:,None]+shore[:,:,None]*[19,26,24]
    out.parent.mkdir(parents=True,exist_ok=True)
    Image.fromarray(np.uint8(np.clip(img,0,255))).save(out,'WEBP',quality=91,method=6)
if __name__=='__main__':terrain(sys.argv[1],Path(__file__).resolve().parents[1]/'site'/'relief.webp')
