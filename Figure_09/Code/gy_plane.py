"""Render every inclined map from corrected station values with crisp high-contrast contours."""
import json
import numpy as np
import matplotlib.tri as mtri
from matplotlib.colors import LinearSegmentedColormap, Normalize, LogNorm, TwoSlopeNorm
from survey_planes import full_cells

def gy_cmap():
    return LinearSegmentedColormap.from_list(
        'signed_gy', ['#1c5f78', '#68b2b4', '#FFFFFF', '#f2b885', '#b84b29'], N=257
    )

def scale(key):
    if key == 'hy':
        return 'Hy', 'cividis', LogNorm(0.02, 35), np.geomspace(0.02, 35, 101), [0.1, 0.5, 1, 5, 15]
    if key == 'hz':
        return 'Hz', 'viridis', Normalize(0, 12), np.linspace(0, 12, 97), [2, 4, 6, 8]
    if key == 'grad':
        return 'gy', gy_cmap(), TwoSlopeNorm(vmin=-2.2, vcenter=0, vmax=2.2), np.linspace(-2.2, 2.2, 89), [-1.0, 0.0, 1.0]
    return 'Gzy', 'RdBu_r', TwoSlopeNorm(vmin=-0.3, vcenter=0, vmax=0.3), np.linspace(-0.3, 0.3, 73), [-0.15, 0.0, 0.15]

def audit_stations(root, data):
    assert len(data) == 160
    return data

def draw_attribute(ax, item, data, assets):
    reg = json.loads((assets / 'registration.json').read_text('utf8'))
    M = np.array(reg['matrix_station_Y_X_1_to_svg_pt'])
    ctrl = np.asarray(reg['control_station_Y_X'])
    assert np.max(np.abs(np.c_[ctrl, np.ones(len(ctrl))] @ M - np.array(reg['control_svg_pt']))) < 1e-5

    key, col, norm, levels, iso = scale(item['id'])
    d = data.sort_values(['X_m', 'Y_m']).reset_index(drop=True)
    tri = full_cells(d, key)
    u = np.unique(tri)
    rmap = np.full(len(d), -1)
    rmap[u] = np.arange(len(u))
    xy = (np.c_[d.Y_m, d.X_m, np.ones(len(d))] @ M * reg['svg_pt_to_original_pixels'] - reg['crop_origin_px']) / reg['crop_size_px'] * [item['w'], item['h']] + [item['x'], item['y']]
    dt = xy[tri[:, 1]] - xy[tri[:, 0]]
    dv = xy[tri[:, 2]] - xy[tri[:, 0]]
    neg = dt[:, 0] * dv[:, 1] - dt[:, 1] * dv[:, 0] < 0
    tri[neg] = tri[neg][:, [0, 2, 1]]
    m = mtri.Triangulation(*xy[u].T, triangles=rmap[tri])
    v = d[key].values.copy()

    # Clip display values only for saturated signed gradient tails (marked <= / >= on colorbars)
    extend = 'both' if key in ('gy', 'Gzy') else 'neither'
    if extend == 'both':
        v_plot = np.clip(v, norm.vmin, norm.vmax)
    else:
        assert np.nanmin(v) >= norm.vmin and np.nanmax(v) <= norm.vmax
        v_plot = v

    art = ax.tricontourf(m, v_plot[u], levels=levels, norm=norm, cmap=col, extend=extend, antialiased=False, zorder=item['z'])
    art.set_edgecolor('face')
    art.set_linewidth(0.06)

    # Crisp high-contrast contour lines matching the old Fig. 9(a) style
    if key in ('Hy', 'Hz'):
        ax.tricontour(m, v_plot[u], levels=iso, colors='#FFFFFF', linewidths=0.38, alpha=0.82, linestyles='solid', zorder=item['z'] + 0.05)
    elif key == 'gy':
        ax.tricontour(m, v_plot[u], levels=iso, colors=['#3f7b88', '#8d9fa4', '#a86742'], linewidths=[0.30, 0.34, 0.30], alpha=0.88, linestyles='solid', zorder=item['z'] + 0.05)
    else:
        ax.tricontour(m, v_plot[u], levels=iso, colors=['#4b6e8c', '#98a6ad', '#9e4c44'], linewidths=[0.30, 0.34, 0.30], alpha=0.85, linestyles='solid', zorder=item['z'] + 0.05)

    # Clean thin outline of the surveyed triangulation envelope (no speckling dots)
    valid = np.isfinite(v)
    ed = []
    for _, s in d[valid].groupby('X_m'):
        ed.append([s.index[s.Y_m.argmin()], s.index[s.Y_m.argmax()]])
    idx = [q[0] for q in ed] + [q[1] for q in ed[::-1]] + [ed[0][0]]
    ax.plot(*xy[idx].T, color='#5b707a', lw=0.36, alpha=0.72, zorder=item['z'] + 0.08)
