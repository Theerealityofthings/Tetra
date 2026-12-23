import json, math, numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, Polygon
D=json.load(open('../case_v1/step_data.json')); C=D['const']; PU=D['puck']
OUT='../case_v1/Tetra_case_drawing.pdf'
GEN=('Material 6061-T6 aluminium. Finish: bead-blasted, CLEAR (silver) anodised. Laser marking after anodising per the DXF files '
     '(MARKING_NOTE.txt). Geometry per the STEP file of the same name (mm); this sheet only adds the threads. Tolerances ISO 2768-m. '
     'Break sharp edges 0.1 mm unless modelled.')
def frame(fig,title,part):
    fig.text(0.03,0.95,f'TETRA RELEASE 1  -  {title}',fontsize=16,weight='bold')
    fig.text(0.03,0.925,f'Thee Reality of Things   |   STEP: {part}.step   |   qty 1 per keyboard (puck: 2)',fontsize=10)
    fig.text(0.03,0.03,GEN,fontsize=8,wrap=True)
import textwrap
def table(ax,rows):
    ax.axis('off'); y=1.0
    for r in rows[1:]:
        head=f'{r[0]}  (x {r[1]}, y {r[2]})'
        ax.text(0,y,head,fontsize=9.5,weight='bold',va='top',transform=ax.transAxes); y-=0.028
        for line in textwrap.wrap(r[3],70):
            ax.text(0.03,y,line,fontsize=8.5,va='top',transform=ax.transAxes); y-=0.024
        y-=0.012
def half_pages(pdf,h):
    nm=h['name']; side='LEFT' if nm=='he_main' else 'RIGHT'
    outer=np.array(h['contours']['outer']['pts']); plate=np.array(h['contours']['plate']['pts'])
    # top shell: M2 threads, seen from inside (from below)
    fig=plt.figure(figsize=(16.5,11.7)); frame(fig,f'{side} TOP SHELL  -  thread callouts (view from below, inside)',f'{nm}_top_shell')
    ax=fig.add_axes([0.04,0.12,0.6,0.78]); ax.add_patch(Polygon(outer,fill=False,lw=1.2))
    ax.add_patch(Polygon(np.array(h['contours']['inner']['pts']),fill=False,lw=0.6,ls='--'))
    rows=[['ID','x','y','Feature']]
    for i,(x,y) in enumerate(h['screws']):
        ax.add_patch(Circle((x,y),C['POST_TOP_R'],fill=False,lw=0.8)); ax.add_patch(Circle((x,y),C['TAP_R'],color='k'))
        ax.annotate(f'T{i+1}',(x,y),(x+4,y+4),fontsize=10,arrowprops=dict(arrowstyle='-',lw=0.6))
        rows.append([f'T{i+1}',f'{x:.2f}',f'{y:.2f}',f'M2x0.4 blind thread, tapped from the post end (z {C["Z_PCB1"]}) upward, '
                     f'full thread at least 1.6 mm (the M2x8 screw engages 1.3 mm), tap drill 1.6 mm to z {C["TAP_TOP"]:.1f}; {C["Z_TOP"]-C["TAP_TOP"]:.1f} mm roof - must NOT break through the top face'])
    ax.set_xlim(outer[:,0].max()+3,outer[:,0].min()-3); ax.set_ylim(outer[:,1].min()-3,outer[:,1].max()+3); ax.set_aspect('equal'); ax.set_xlabel('x (mm, STEP)'); ax.set_ylabel('y (mm, STEP)'); ax.grid(lw=0.3)
    table(fig.add_axes([0.66,0.12,0.32,0.78]),rows); pdf.savefig(fig); plt.close(fig)
    # bottom plate: from outside (below)
    fig=plt.figure(figsize=(16.5,11.7)); frame(fig,f'{side} BOTTOM PLATE  -  thread and hole callouts (view from below, outside)',f'{nm}_bottom_plate')
    ax=fig.add_axes([0.04,0.12,0.6,0.78]); ax.add_patch(Polygon(plate,fill=False,lw=1.2))
    rows=[['ID','x','y','Feature']]
    for i,(x,y) in enumerate(h['bolts']):
        ax.add_patch(Circle((x,y),C['BOLT_TAP_R'],color='k')); ax.annotate(f'P{i+1}',(x,y),(x+3,y+3),fontsize=10,arrowprops=dict(arrowstyle='-',lw=0.6))
        rows.append([f'P{i+1}',f'{x:.2f}',f'{y:.2f}',f'M2.5x0.45 blind thread from the outside face, full thread 3.6 mm min, tap drill 2.05 mm x 4.0 mm deep; 0.5 mm roof, do not break through'])
    for i,(x,y) in enumerate(h['screws']):
        ax.add_patch(Circle((x,y),C['CBORE_R'],fill=False)); ax.add_patch(Circle((x,y),C['CLR_R'],fill=False))
        ax.annotate(f'S{i+1}',(x,y),(x+4,y-4),fontsize=10,arrowprops=dict(arrowstyle='-',lw=0.6))
        rows.append([f'S{i+1}',f'{x:.2f}',f'{y:.2f}',f'2.2 mm through hole, counterbore 4.2 mm x {C["CBORE_D"]} mm deep from the outside (no thread)'])
    if h['boot']:
        x,y=h['boot']; ax.add_patch(Circle((x,y),C['BOOT_HOLE_R'],fill=False)); ax.annotate('B',(x,y),(x+4,y+4),fontsize=10,arrowprops=dict(arrowstyle='-',lw=0.6))
        rows.append(['B',f'{x:.2f}',f'{y:.2f}','2.0 mm through hole, 0.3 mm x 45 deg chamfer on the outside (no thread)'])
    m=h['mount']; ax.add_patch(Circle(m,PU['R'],fill=False,ls=':')); ax.text(m[0],m[1],'puck',ha='center',fontsize=9,color='0.4')
    ax.set_xlim(outer[:,0].max()+3,outer[:,0].min()-3); ax.set_ylim(outer[:,1].min()-3,outer[:,1].max()+3); ax.set_aspect('equal'); ax.set_xlabel('x (mm, STEP)'); ax.set_ylabel('y (mm, STEP)'); ax.grid(lw=0.3)
    table(fig.add_axes([0.66,0.12,0.32,0.78]),rows); pdf.savefig(fig); plt.close(fig)
with PdfPages(OUT) as pdf:
    for h in D['halves']: half_pages(pdf,h)
    fig=plt.figure(figsize=(16.5,11.7)); frame(fig,'PUCK  -  thread and hole callouts (view of the underside, z = 0 face)','puck')
    ax=fig.add_axes([0.06,0.14,0.5,0.74]); ax.add_patch(Circle((0,0),PU['R'],fill=False,lw=1.2))
    ax.add_patch(Circle((0,0),PU['CSK_R'],fill=False)); ax.add_patch(Circle((0,0),PU['TAP_R'],color='k')); ax.annotate('U',(0,0),(5,-5),fontsize=10,arrowprops=dict(arrowstyle='-',lw=0.6))
    rows=[['ID','x','y','Feature'],['U','0.00','0.00',f'3/8"-16 UNC blind thread from the underside (ARRI pin-lock standard), full thread 6.5 mm min, tap drill 7.94 mm x {PU["TAP_DEPTH"]} mm deep, 10 mm x 90 deg countersink at the mouth; 1 mm roof, do not break through']]
    for i,(x,y) in enumerate(PU['pins']):
        ax.add_patch(Circle((x,y),PU['PIN_HOLE_R'],fill=False)); ax.annotate(f'L{i+1}',(x,y),(x+3,y+3),fontsize=10,arrowprops=dict(arrowstyle='-',lw=0.6))
        rows.append([f'L{i+1}',f'{x:.2f}',f'{y:.2f}',f'3.1 mm x {PU["PIN_DEPTH"]} mm deep, flat bottom OK (locating pin hole, no thread)'])
    for i,(x,y) in enumerate(PU['bolts']):
        ax.add_patch(Circle((x,y),PU['CBORE_R'],fill=False)); ax.add_patch(Circle((x,y),PU['BOLT_CLR_R'],fill=False))
        ax.annotate(f'K{i+1}',(x,y),(x+3,y-3),fontsize=10,arrowprops=dict(arrowstyle='-',lw=0.6))
        rows.append([f'K{i+1}',f'{x:.2f}',f'{y:.2f}',f'2.8 mm through, counterbore 4.9 mm x {PU["CBORE_D"]} mm deep from the underside (no thread)'])
    ax.set_xlim(-20,20); ax.set_ylim(-20,20); ax.set_aspect('equal'); ax.grid(lw=0.3)
    table(fig.add_axes([0.6,0.14,0.38,0.74]),rows); pdf.savefig(fig); plt.close(fig)
print('ok')
