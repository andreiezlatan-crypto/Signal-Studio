"""Display-only interpolation of phase distributions, never recovered traces.

Linear interpolation of inverse CDFs transports density between adjacent phase
columns without treating coarse voltage pixels as horizontal waveform segments.
Empty native columns remain empty. Numerical analysis never uses this raster.
"""
import numpy as np
from scipy.ndimage import gaussian_filter
from .eye_publication import view_geometry, sample_view


class DistributionSampler:
    def __init__(self, density, softness=.65):
        self.density = np.asarray(density, dtype=np.float32)
        self.mass = self.density.sum(axis=0, dtype=np.float64)
        self.pairs = {}
        self.softness = float(np.clip(softness, 0, 3))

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
        voltage_edges = (bottom-y0 + np.arange(height+1)*display_dy)/native_dy
        for j in range(width):
            if masses[j] <= 0:continue
            qa, qb, levels = self.pair(int(left[j]), int(right[j]))
            q = qa*(1-fraction[j])+qb*fraction[j]
            # Exact integration of piecewise-uniform native bins. Repeated
            # probability levels encode empty voltage gaps without filling them.
            cdf = np.interp(voltage_edges, q, levels, left=0., right=1.)
            out[:, j] = np.diff(cdf)*masses[j]*native_dy/display_dy
        # Bounded native-grid antialiasing, never applied to measurements.
        voltage_sigma = max(.65, (.45+.35*self.softness)*native_dy/display_dy)
        time_sigma = max(.65, (.04+.06*self.softness)*native_dx/((hi-lo)/width))
        out = gaussian_filter(out, (voltage_sigma, time_sigma), mode='reflect')
        out[:, self.mass[cell] == 0] = 0
        return out, bounds

    def pair(self, left, right):
        key = (left, right)
        if key in self.pairs:return self.pairs[key]
        def support(column):
            bins = np.flatnonzero(self.density[:, column])
            cdf = np.r_[0., np.cumsum(self.density[bins, column], dtype=np.float64)/self.mass[column]]
            cdf[-1] = 1.
            return bins, cdf
        bins_a, cdf_a = support(left)
        bins_b, cdf_b = support(right)
        levels = np.unique(np.r_[cdf_a, cdf_b])
        midpoints = (levels[:-1]+levels[1:])*.5
        ends = np.column_stack((levels[:-1], levels[1:]))
        def inverse(bins, cdf):
            index = np.clip(np.searchsorted(cdf, midpoints, side='right')-1, 0, len(bins)-1)
            return (bins[index, None]+(ends-cdf[index, None])/np.diff(cdf)[index, None]).ravel()
        result = inverse(bins_a, cdf_a), inverse(bins_b, cdf_b), ends.ravel()
        # Bounded cache: pairs are reused by adjacent pixels and export renders.
        if len(self.pairs) >= 128:self.pairs.pop(next(iter(self.pairs)))
        self.pairs[key] = result
        return result
