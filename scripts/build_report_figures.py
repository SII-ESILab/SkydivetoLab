"""Scientific report figures from published images and recorded state snapshots."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch,FancyArrowPatch
    from PIL import Image
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'pdf.fonttype':42,
        'text.color':'#172e45','axes.labelcolor':'#172e45'})
    output=ROOT/'paper/figures';output.mkdir(exist_ok=True,parents=True)
    def box(ax,x,y,w,h,color='#eaf1f7',edge='none'):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.02,rounding_size=.09',
            linewidth=1.3,facecolor=color,edgecolor=edge))

    fig=plt.figure(figsize=(10.4,3.3));ax=fig.add_axes([0,0,1,1]);ax.set(xlim=(0,10.4),ylim=(0,3.3));ax.axis('off')
    box(ax,.06,.58,2.13,2.37,'#e2f2ef');box(ax,2.74,.58,4.76,2.37,'#eef3fa');box(ax,8.03,.58,2.3,2.37,'#faeee0')
    ax.text(.23,2.69,'SCREEN AGENT',fontsize=10,color='#087f8c',weight='bold')
    ax.text(.23,2.25,'Observe. Act.',fontsize=17,weight='bold')
    ax.text(.23,1.72,'Screenshots',fontsize=11);ax.text(.23,1.30,'Mouse + keyboard',fontsize=11)
    ax.text(.23,.88,'Direct / static notes',fontsize=10)
    ax.text(2.92,2.69,'SCIENTIFIC TASK INTERFACES',fontsize=10,color='#526fc5',weight='bold')
    for location,file in [([.28,.31,.20,.44],'cap-removal-motion-preview.jpg'),([.51,.31,.20,.44],'eds-area-maps-preview.jpg')]:
        pic=fig.add_axes(location);pic.imshow(Image.open(ROOT/'dist/media'/file));pic.axis('off')
    ax.text(3.86,.81,'Original robot skills',ha='center',fontsize=10)
    ax.text(6.26,.81,'Instrument workflows',ha='center',fontsize=10)
    ax.text(8.20,2.69,'EVIDENCE + METRICS',fontsize=10,color='#996526',weight='bold')
    for y,title,body in [(2.22,'Completion','Declared checks + k/n'),(1.63,'Efficiency','Wall time + input counts'),(1.04,'Audit trail','Run JSON + full video')]:
        ax.text(8.20,y,title,weight='bold',fontsize=12);ax.text(8.20,y-.23,body,fontsize=9.5)
    for x1,x2 in [(2.23,2.68),(7.55,7.98)]:ax.add_patch(FancyArrowPatch((x1,1.77),(x2,1.77),arrowstyle='-|>',mutation_scale=18,linewidth=1.7,color='#488d95'))
    box(ax,.06,.04,10.27,.32,'#172e45');ax.text(5.2,.20,'Task sources  |  Explicit assistance  |  Successes, failures and infrastructure errors retained',color='white',fontsize=10,ha='center',va='center')
    fig.savefig(output/'overview.pdf',bbox_inches='tight');plt.close(fig)

    images=[('A  Dual-arm pipetting','dual-arm-pipetting-preview.jpg'),('B  Dual-arm cap removal','cap-removal-motion-preview.jpg'),
            ('C  Tube rack transfer','tube-transfer-preview.jpg'),('D  Beaker transport (port)','beaker-transport-preview.jpg'),
            ('E  SEM interface','sem-preparation-preview.jpg'),('F  XRD interface','xrd-preparation-preview.jpg'),
            ('G  EDS point analysis','skydive-eds-preview.jpg'),('H  EDS area composite','eds-area-maps-preview.jpg')]
    fig,axes=plt.subplots(2,4,figsize=(10.4,4.35))
    for ax,(label,file) in zip(axes.flat,images):
        ax.imshow(Image.open(ROOT/'dist/media'/file));ax.axis('off');ax.set_title(label,loc='left',fontsize=9,weight='bold',pad=6)
    fig.tight_layout(pad=.4,w_pad=.7,h_pad=.9);fig.savefig(output/'tasks.pdf',bbox_inches='tight',dpi=220);plt.close(fig)

    record=json.loads((ROOT/'dist/records/prospective-20261218T175751-sem-scan-r3-c06a3e.json').read_text())
    steps=record['upstream']['steps'];chamber=[s for s in steps if s['target'].get('dom_selector')=='#btn-chamber'];last=steps[-1]
    events=[chamber[0],chamber[1],last]
    fig,ax=plt.subplots(figsize=(10.4,2.9));ax.set(xlim=(0,10.4),ylim=(0,2.9));ax.axis('off')
    for i,event in enumerate(events):
        x=.06+i*3.48;state=event['state_snapshot'];color='#fff1df' if i==1 else '#eaf1f7'
        box(ax,x,.45,3.22,2.2,color,'#d39a50' if i==1 else 'none')
        title=['Open chamber','Second chamber click','Save image'][i]
        ax.text(x+.14,2.39,f"{event['timestamp_offset_sec']:.2f} s  |  {title}",fontsize=11,weight='bold')
        ax.text(x+.14,1.93,'Chamber state: '+('open' if state['chamber_open'] else 'closed'),fontsize=11)
        ax.text(x+.14,1.51,'Button label: '+state['chamber_btn_text'],fontsize=11)
        ax.text(x+.14,1.09,'Event tagged: '+event['subtask_id'],fontsize=11)
        ax.text(x+.14,.68,'S3 closure check: still false',fontsize=10,color='#a2641b' if i else '#5a6875')
        if i<2:ax.add_patch(FancyArrowPatch((x+3.25,1.55),(x+3.44,1.55),arrowstyle='-|>',mutation_scale=15,color='#488d95'))
    ax.text(5.2,.12,'The second click closes the state before the animated label changes; the event classifier still records S2.',ha='center',fontsize=10)
    fig.tight_layout(pad=.2);fig.savefig(output/'acquisition_audit.pdf',bbox_inches='tight');plt.close(fig)
    print('Overview, eight-task montage and recorded SEM state/check timeline generated.')


if __name__=='__main__':main()
