"""Display-only interpolation of phase distributions, never recovered traces.

Linear interpolation of inverse CDFs transports density between adjacent phase
columns without treating coarse voltage pixels as horizontal waveform segments.
Empty native columns remain empty. Numerical analysis never uses this raster.
"""
import numpy as np
from scipy.ndimage import gaussian_filter
from signalstudio.eye_publication import view_geometry, sample_view


class DistributionSampler:
    def __init__(self, density):
        self.density = np.asarray(density, dtype=np.float32)
        self.mass = self.density.sum(axis=0, dtype=np.float64)
        self.quantiles = None

    def __call__(self, density, extent, view, pixels):
        geometry = view_geometry(self.density.shape, extent, view, pixels)
        if geometry is None:
            return None
        (height, width), bounds = geometry
        x0, x1, y0, y1 = extent
        lo, hi, bottom, top = bounds
        rows, cols = self.density.shape
        native_dx = (x1-x0)/cols
        # Already dense acquisitions need only renderer-sized interpolation.
        if native_dx / ((hi-lo)/width) < 3:
            out, bounds = sample_view(self.density, extent, view, pixels, order=1)
            x = lo+(np.arange(width)+.5)*(hi-lo)/width
            cell = np.clip(((x-x0)/native_dx).astype(int), 0, cols-1)
            out[:, self.mass[cell] == 0] = 0
            return out, bounds
        if self.quantiles is None:
            count = min(4096, max(1024, rows*4))
            levels = (np.arange(count)+.5)/count
            edges = np.arange(rows+1)
            self.quantiles = np.zeros((count, cols), dtype=np.float32)
            for j in np.flatnonzero(self.mass):
                cdf = np.r_[0., np.cumsum(self.density[:, j], dtype=np.float64)/self.mass[j]]
                self.quantiles[:, j] = np.interp(levels, cdf, edges)
        count = len(self.quantiles)
        x = lo+(np.arange(width)+.5)*(hi-lo)/width
        phase = (x-x0)/native_dx-.5
        left = np.clip(np.floor(phase).astype(int), 0, cols-1)
        right = np.minimum(left+1, cols-1)
        fraction = np.clip(phase-left, 0, 1)
        cell = np.clip(((x-x0)/native_dx).astype(int), 0, cols-1)
        bridge = (self.mass[left]>0) & (self.mass[right]>0)
        left = np.where(bridge, left, cell)
        right = np.where(bridge, right, cell)
        fraction = np.where(bridge, fraction, 0.)
        masses = self.mass[left]*(1-fraction)+self.mass[right]*fraction
        out = np.zeros((height, width), dtype=np.float32)
        native_dy = (y1-y0)/rows
        display_dy = (top-bottom)/height
        for start in range(0, width, 32):
            stop = min(width, start+32); size = stop-start
            f = fraction[start:stop]
            q = self.quantiles[:, left[start:stop]]*(1-f)+self.quantiles[:, right[start:stop]]*f
            positions = (y0+q*native_dy-bottom)/display_dy-.5
            lower = np.floor(positions).astype(np.int32); part = positions-lower
            block = np.zeros(height*size, dtype=np.float64)
            weights = masses[start:stop]/count*native_dy/display_dy
            for indices, share in ((lower, 1-part), (lower+1, part)):
                valid = (indices>=0)&(indices<height)
                ids = indices*size+np.arange(size)
                block += np.bincount(ids[valid], weights=(share*weights)[valid], minlength=block.size)
            out[:, start:stop] = block.reshape(height, size)
        # Subpixel antialiasing, not a filter on the measurement histogram.
        out = gaussian_filter(out, (max(.65, .45*native_dy/display_dy), .65), mode='reflect')
        out[:, self.mass[cell] == 0] = 0
        return out, bounds
