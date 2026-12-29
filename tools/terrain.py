"""Render a WebP relief layer directly from a pixel-registered GMT grid.

Requires netCDF4, NumPy and Pillow. Example:
python tools/terrain.py earth_relief_06m_p.grd
python tools/terrain.py --tiles directory_with_72_earth_relief_01m_p_jp2_files
The directory contains the official 30° GMT tiles, in their original names.
Source https://www.generic-mapping-tools.org/remote-datasets/earth-relief.html
"""
from pathlib import Path
from functools import lru_cache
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
    layer = relief(z)
    out.parent.mkdir(parents=True, exist_ok=True)
    # A 2880 px circumference resolves a 917 px diameter globe.
    layer.thumbnail((2880, 1440), Image.Resampling.LANCZOS)
    layer.save(out, 'WEBP', quality=82, method=6)
    # Same geographic bounds as the detail layer. A first view of the
    # continents should not wait for a complete large image transfer.
    layer.thumbnail((864, 432), Image.Resampling.LANCZOS)
    layer.save(out.with_name('relief-preview.webp'), 'WEBP', quality=66, method=6)


def relief(z, detailed=False):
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
    contrast = (176, 208) if detailed else (310, 470)
    light = np.tanh((.86*dx+.76*dy) / np.where(land, *contrast))
    broad = np.roll(z,-2,axis=1)-np.roll(z,2,axis=1)
    broad[2:-2] += z[4:]-z[:-4]
    shade = np.where(land, 54., 41.)*light + 22.*np.tanh(broad/(930. if detailed else 1800.))
    shore = land & (~np.roll(land,1,axis=1) | ~np.roll(land,-1,axis=1))
    shore[1:] |= land[1:] & ~land[:-1]
    shore[:-1] |= land[:-1] & ~land[1:]
    shade[shore] -= 43
    rgb = np.empty((*z.shape, 3), dtype='uint8')
    for k in range(3):
        tint = np.interp(z, steps, [row[k] for row in colors])
        rgb[:,:,k] = np.clip(tint + shade, 0, 255)
    return Image.fromarray(rgb)


def tiles(src, out):
    """Render 15° WebP blocks. Compute gradients across seams and dateline."""
    out.mkdir(parents=True, exist_ok=True)

    @lru_cache(42)
    def values(x, y):
        lon, lat = x*30-180, 60-y*30
        name = f'{"N" if lat>=0 else "S"}{abs(lat):02}{"E" if lon>=0 else "W"}{abs(lon):03}'
        with Image.open(src / (name+'.earth_relief_01m_p.jp2')) as image:
            # Pillow converts signed JPEG2000 samples to unsigned 16-bit.
            # GMT earth_relief_01m_p stores two counts per metre.
            assert image.size==(1800,1800) and image.mode=='I;16'
            data = np.asarray(image)
            assert data.min()>0 and data.max()<57000
            return (data.astype('float32') - 32768)*0.5

    for y in range(6):
        for x in range(12):
            # Read two extra neighbours in each direction before shading.
            block = np.pad(values(x,y), 2, mode='edge')
            for dy in (-1,0,1):
                if not 0<=y+dy<6:
                    continue
                for dx in (-1,0,1):
                    if not dx and not dy:
                        continue
                    z = values((x+dx)%12, y+dy)
                    dst = [slice(2,-2), slice(-2,None), slice(None,2)]
                    src_edge = [slice(None), slice(None,2), slice(-2,None)]
                    block[dst[dy],dst[dx]] = z[src_edge[dy],src_edge[dx]]
            rgb = relief(block, True)
            for j in range(2):
                for i in range(2):
                    u,v = 2+900*i, 2+900*j
                    tile = rgb.crop((u,v,u+900,v+900))
                    tile.save(out/f'{x*2+i}-{y*2+j}.webp', 'WEBP', quality=78, method=4)
            print('Rendered',x,y,flush=True)


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]/'site'
    if sys.argv[1] == '--tiles':
        tiles(Path(sys.argv[2]), root/'terrain')
    else:
        terrain(sys.argv[1], root/'relief.webp')
