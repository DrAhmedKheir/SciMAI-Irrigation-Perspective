import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams.update({
    'font.family': 'Liberation Sans', 'font.size': 7, 'axes.labelsize': 7, 'axes.titlesize': 7.5,
    'xtick.labelsize': 6.5, 'ytick.labelsize': 6.5, 'legend.fontsize': 6.5, 'axes.linewidth': 0.6,
    'xtick.major.width': 0.6, 'ytick.major.width': 0.6, 'xtick.major.size': 2.5, 'ytick.major.size': 2.5,
    'axes.spines.top': False, 'axes.spines.right': False, 'pdf.fonttype': 42, 'svg.fonttype': 'none',
    'axes.edgecolor': '#444444', 'xtick.color': '#444444', 'ytick.color': '#444444', 'axes.labelcolor': '#191919',
    'text.color': '#191919', 'legend.frameon': False,
})
PAL = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#6a4ce2']
INK = '#191919'; INK2 = '#666666'; GRID = '#e6e6e6'
NAVY = '#0e3d7e'; BLUE = '#257de0'; PALE = '#eef4fc'; WARN = '#a3361b'; PALEW = '#fdf1ea'
MM = 1 / 25.4
W2 = 183 * MM; W1 = 89 * MM


def box(ax, x, y, w, h, text, fc='white', ec=INK2, lw=0.7, fs=6.8, weight='normal', color=INK, r=0.012, ha='center', style=None):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={r}', fc=fc, ec=ec, lw=lw, transform=ax.transAxes)
    ax.add_patch(p)
    tx = x + w / 2 if ha == 'center' else x + 0.008
    ax.text(tx, y + h / 2, text, ha=ha, va='center', fontsize=fs, fontweight=weight, color=color, transform=ax.transAxes,
            linespacing=1.25, style=style)
    return p


def arrow(ax, x0, y0, x1, y1, color=INK2, lw=0.7, style='-|>', ms=6, ls='-', cs='arc3,rad=0'):
    a = FancyArrowPatch((x0, y0), (x1, y1), arrowstyle=style, mutation_scale=ms, color=color, lw=lw,
                        transform=None, linestyle=ls, connectionstyle=cs)
    a.set_transform(ax.transAxes)
    ax.add_patch(a)


def panel(ax, letter, x=-0.02, y=1.02):
    ax.text(x, y, letter, transform=ax.transAxes, fontsize=8, fontweight='bold', va='bottom', ha='left')


def save(fig, name):
    import pathlib
    out = pathlib.Path(__file__).resolve().parents[1] / 'figures' / ('supplementary' if name.startswith('FigS') else 'main')
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / f'{name}.pdf')
    fig.savefig(out / f'{name}.png', dpi=450)
    if not name.startswith('FigS'):
        fig.savefig(out / f'{name}.tif', dpi=450, pil_kwargs={'compression': 'tiff_lzw'})
