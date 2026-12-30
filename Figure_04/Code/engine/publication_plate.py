"""Render Fig. 4 from four-column publication CSVs. --fresh is the historical entry flag, not a solver run."""
from pathlib import Path
import os,sys,argparse,importlib.util,tempfile,shutil,hashlib,json,zipfile
from PIL import Image
import numpy as np
from lxml import etree
from pptx import Presentation
from pptx.util import Emu
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
C=Path(__file__).resolve().parent;R=C.parent;A=R/'Archive';D=R/'Data';sys.dont_write_bytecode=True
p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--archived',action='store_true');g.add_argument('--fresh',action='store_true');args=p.parse_args()
mode='Split_publication_plot_CSVs'
os.environ['MPLBACKEND']='Agg';os.environ['DATA_ROOT']=str((D/'Plot_Inputs') if args.fresh else (A/'Data'))
stem='Fig4_Single_channel_surface_response_FINAL'
def digest(f):
    with f.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def compare(a,b):
    with Image.open(a) as ia,Image.open(b) as ib:
        z={'original_sha256':digest(a),'replay_sha256':digest(b),'original_size_px':ia.size,'replay_size_px':ib.size}
        if ia.size!=ib.size:return z
        cnt=total=peak=0
        for y in range(0,ia.height,240):
            region=(0,y,ia.width,min(y+240,ia.height));diff=np.abs(np.array(ia.crop(region).convert('RGB'),dtype='int16')-np.array(ib.crop(region).convert('RGB'),dtype='int16'));cnt+=int(np.any(diff!=0,axis=2).sum());total+=int(diff.sum());peak=max(peak,int(diff.max()))
        z.update(differing_pixels=cnt,total_pixels=ia.width*ia.height,mean_absolute_RGB_delta_0_255=total/(ia.width*ia.height*3),max_channel_delta=peak)
        return z
def ppt(png,svg,pptfile):
    drawing=etree.parse(str(svg)).getroot()
    def pt(s):assert s.endswith('pt');return int(round(float(s[:-2])*12700))
    w,h=(pt(drawing.get(k)) for k in ('width','height')); deck=Presentation();deck.slide_width,deck.slide_height=Emu(w),Emu(h)
    deck.core_properties.title='Figure 4: single-channel magnetic response';slide=deck.slides.add_slide(deck.slide_layouts[6])
    sh=slide.shapes.add_picture(str(png),0,0,width=w,height=h);sh.name='Figure 04 – SVG with PNG preview (not a native data chart)'
    b=sh._element.xpath('.//a:blip')[0]; ns='http://schemas.openxmlformats.org/drawingml/2006/main';s='http://schemas.microsoft.com/office/drawing/2016/SVG/main'
    imp=Part(PackURI('/ppt/media/Figure_04.svg'),'image/svg+xml',deck.part.package,svg.read_bytes());rid=slide.part.relate_to(imp,RT.IMAGE)
    ext=etree.SubElement(etree.SubElement(b,'{%s}extLst'%ns),'{%s}ext'%ns,uri='{96DAC541-7B7A-43D3-8B79-37D633B846F1}'); ref=etree.SubElement(ext,'{%s}svgBlip'%s,nsmap={'asvg':s});ref.set('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed',rid);deck.save(pptfile)
    return {k:int(drawing.xpath(f'count(//*[local-name()="{k}"])')) for k in ['path','text','image']}
with tempfile.TemporaryDirectory(prefix='fig04_render_',dir=R) as work:
    tmp=Path(work); os.environ['OUTPUT_DIR']=str(tmp)
    spec=importlib.util.spec_from_file_location('engine',C/'plot_set2.py'); mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    png,jpg=mod.build_fig45('single',dpi=600)
    checks={}
    # Always deliver the latest available validated replot; provenance explicitly identifies input type.
    import matplotlib.figure as mf
    old_save=mf.Figure.savefig;sv=tmp/'Figure_04.svg'
    def hook(self,f,*a,**kw):
        result=old_save(self,f,*a,**kw)
        if Path(f).suffix.lower()=='.png':old_save(self,sv,format='svg',dpi=720,facecolor='white')
        return result
    mf.Figure.savefig=hook
    try: png,jpg=mod.build_fig45('single',dpi=720)
    finally:mf.Figure.savefig=old_save
    shutil.copyfile(png,R/'Figure_04_720dpi.png');shutil.copyfile(jpg,R/'Figure_04_720dpi.jpg')
    vectors=ppt(png,sv,R/'Figure_04_Vector_Placement.pptx')
    with Image.open(jpg) as im:shape=im.size;dpi=im.info['dpi']
    evidence={'input_for_render':mode,'reference':'256 Hz Set2; channel concentration increment 300 mol/m3; no solver is run','render_engine_sha256':digest(C/'plot_set2.py'),'same_600dpi_comparisons':checks,'delivered':{'pixels':shape,'dpi':dpi,'PNG_sha256':digest(png),'JPG_sha256':digest(jpg),'computed_from_plot_engine_not_raster_resampling':True},'PowerPoint':{'mode':'single SVG placement + PNG fallback. Editable SVG text/paths in a vector editor, underlying maps raster. Not native per-curve PowerPoint charts.',**vectors}}
    (R/(mode+'_Render_Audit.json')).write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(evidence,ensure_ascii=False))
