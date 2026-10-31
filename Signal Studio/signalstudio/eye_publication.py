"""Viewport-aware density interpolation before colour/alpha, for publication.

Only the displayed histogram is sampled. All analysis retains native bins.
Unlike upscaling a full RGBA bitmap, zoom and export sample the visible density
at the actual renderer size, then apply stroke/colour/opacity to smooth values.
"""
import numpy as np
from scipy.ndimage import affine_transform
from matplotlib.image import AxesImage

MAX_PUBLICATION_PIXELS = 8_400_000


def sample_view(density, extent, view, pixels, max_pixels=MAX_PUBLICATION_PIXELS, *, order=3, minimum=0.):
    """Cubic sample of the visible rectangle with original pixel-edge mapping."""
    geometry=view_geometry(density.shape,extent,view,pixels,max_pixels)
    if geometry is None:return None
    shape,bounds=geometry
    return _sample_geometry(density,extent,shape,bounds,order,minimum)


def view_geometry(shape, extent, view, pixels, max_pixels=MAX_PUBLICATION_PIXELS):
    x0,x1,y0,y1=extent
    vx0,vx1=sorted(view[:2]);vy0,vy1=sorted(view[2:])
    lo=max(x0,vx0);hi=min(x1,vx1);bottom=max(y0,vy0);top=min(y1,vy1)
    if hi<=lo or top<=bottom:return None
    width=max(2,int(np.ceil(pixels[0]*(hi-lo)/(vx1-vx0))))
    height=max(2,int(np.ceil(pixels[1]*(top-bottom)/(vy1-vy0))))
    factor=min(1.,np.sqrt(max_pixels/(width*height)))
    width=min(max(2,int(width*factor)),max_pixels//2)
    height=min(max(2,int(height*factor)),max_pixels//width)
    return (height,width),(lo,hi,bottom,top)


def _sample_geometry(density,extent,shape,bounds,order,minimum):
    x0,x1,y0,y1=extent
    lo,hi,bottom,top=bounds
    height,width=shape
    rows,cols=density.shape
    dx=(hi-lo)/width*cols/(x1-x0);dy=(top-bottom)/height*rows/(y1-y0)
    offset=((bottom-y0)*rows/(y1-y0)+dy/2-.5,
            (lo-x0)*cols/(x1-x0)+dx/2-.5)
    image=affine_transform(density,np.diag([dy,dx]),offset=offset,
        output_shape=(height,width),output=np.float32,order=order,
        mode='nearest',prefilter=True)
    np.clip(image,minimum,float(np.max(density)),out=image)
    return image,(lo,hi,bottom,top)


class PublicationEyeImage(AxesImage):
    """Re-rasterize visible scalar density on each screen/export render."""
    def __init__(self,ax,density,*,extent,mapper,cmap,norm,opacity=1.,zorder=0,auxiliary=None,sampler=None):
        super().__init__(ax,origin='lower',extent=extent,cmap=cmap,norm=norm,
                         interpolation='bilinear',interpolation_stage='rgba',resample=True)
        self.density=np.asarray(density,dtype=np.float32)
        self.mapper=mapper;self.auxiliary=auxiliary;self.sampler=sampler or sample_view
        self.set_data(self.density)
        self.set_alpha(opacity);self.set_zorder(zorder)
        self.set_clip_path(ax.patch)
        ax.add_image(self)
        self.set_extent(extent)

    def make_image(self,renderer,magnification=1.,unsampled=False):
        ax=self.axes
        view=(*ax.get_xlim(),*ax.get_ylim())
        # Additional samples antialias alpha boundaries at high zoom. The
        # temporary buffer is capped and discarded after rendering each layer.
        pixels=(ax.bbox.width*magnification*1.5,ax.bbox.height*magnification*1.5)
        sampled=self.sampler(self.density,self.get_extent(),view,pixels)
        if sampled is None:return None,0,0,None
        density,extent=sampled
        proxy=AxesImage(ax,origin='lower',extent=extent,interpolation='bilinear',
                        interpolation_stage='rgba',resample=True)
        proxy.set_transform(self.get_transform())
        proxy.set_clip_box(self.get_clip_box());proxy.set_clip_path(self.get_clip_path())
        proxy.set_alpha(self.get_alpha())
        if self.auxiliary is None:rgba=self.mapper(density)
        else:
            aux,_=sample_view(self.auxiliary,self.get_extent(),view,pixels,order=1,minimum=-1.)
            rgba=self.mapper(density,aux)
        proxy.set_data(rgba)
        return proxy.make_image(renderer,magnification,unsampled=False)
