"""Render a WebP relief layer directly from a pixel-registered GMT grid.

Requires netCDF4, NumPy and Pillow. Example:
python tools/terrain.py earth_relief_06m_p.grd
Source https://www.generic-mapping-tools.org/remote-datasets/earth-relief.html
"""
from pathlib import Path
import sys
from netCDF4 import Dataset
import numpy as np
from PIL import Image


def terrain(src, out):
    with Dataset(src) as grid:
        assert grid.node_offset == 1, 'Use a pixel-registered global grid'
        lat, lon = grid['lat'][:], grid['lon'][:]
        assert len(lon) == 2 * len(lat)
        half = 180 / len(lon)
        assert np.allclose(lon, np.linspace(-180+half, 180-half, len(lon)), atol=1e-5)
        assert np.allclose(lat, np.linspace(-90+half, 90-half, len(lat)), atol=1e-5)
        raw = grid['z'][:]
        assert not np.ma.is_masked(raw) and np.isfinite(raw).all()
        z = np.array(raw[::-1], dtype='float32')
    # Paper and sandstone on land, cool stone at sea. Topography is a
    # qualitative shaded background. Points use their own independent scale.
    steps = [-10800, -6700, -4600, -2600, -850, -145, -1, 0, 300, 1150, 2600, 4300, 5500, 6900]
    colors = [[95,109,119], [129,142,150], [155,167,172], [176,188,190],
              [197,208,208], [207,217,216], [217,224,221], [248,244,229],
              [246,241,224], [234,224,200], [224,206,180], [195,178,158],
              [213,205,192], [250,248,244]]
    land = z >= 0
    # NW lighting at two scales. Wrap only in longitude. Limit shadows so
    # symbols and coastlines remain legible when the globe is reduced.
    dy = np.gradient(z, axis=0)
    dx = (np.roll(z,-1,axis=1)-np.roll(z,1,axis=1)) * .5
    light = np.tanh((.86*dx+.76*dy) / np.where(land, 310, 470))
    broad = np.roll(z,-2,axis=1)-np.roll(z,2,axis=1)
    broad[2:-2] += z[4:]-z[:-4]
    shade = np.where(land, 54., 41.)*light + 22.*np.tanh(broad/1800.)
    shore = land & (~np.roll(land,1,axis=1) | ~np.roll(land,-1,axis=1))
    shore[1:] |= land[1:] & ~land[:-1]
    shore[:-1] |= land[:-1] & ~land[1:]
    shade[shore] -= 43
    rgb = np.empty((*z.shape, 3), dtype='uint8')
    for k in range(3):
        tint = np.interp(z, steps, [row[k] for row in colors])
        rgb[:,:,k] = np.clip(tint + shade, 0, 255)
    out.parent.mkdir(parents=True, exist_ok=True)
    # A 2880 px circumference resolves a 917 px diameter globe. Filtering
    # before encoding reduces transfer cost and aliasing on small screens.
    layer = Image.fromarray(rgb)
    layer.thumbnail((2880, 1440), Image.Resampling.LANCZOS)
    layer.save(out, 'WEBP', quality=82, method=6)


if __name__ == '__main__':
    terrain(sys.argv[1], Path(__file__).resolve().parents[1]/'site'/'relief.webp')
