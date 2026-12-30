"""Create a single-slide editable 12-panel figure from the unchanged release plotting code.
The 12 panels and shared legend are separately selectable SVG graphics; three legend
samples are native PowerPoint line objects. Profile values are edited in the source data.
"""
from pathlib import Path
import io, sys, tempfile, os, json, hashlib
from lxml import etree as ET
import numpy as np
from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_CONNECTOR
from pptx.util import Pt
from pptx.dml.color import RGBColor
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from zipfile import ZipFile
S=Path(__file__).resolve().parent; OUT=S.parent
NS_A="http://schemas.openxmlformats.org/drawingml/2006/main"
NS_ASVG="http://schemas.microsoft.com/office/drawing/2016/SVG/main"
NS_R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_SVG="http://www.w3.org/2000/svg"
EMU=12700; DPI=360; PT=72
def ipt(x):return int(round(EMU*x))
def fpimg(im):
    bio=io.BytesIO();im.save(bio,'PNG');bio.seek(0);return bio
def add_panel(slide,bio,svg,box,name):
    x,y,w,h=box
    pic=slide.shapes.add_picture(bio,ipt(x),ipt(y),ipt(w),ipt(h));pic.name=name
    stem='fig05_'+name.split()[0]
    part=Part(PackURI('/ppt/media/'+stem+'.svg'),'image/svg+xml',slide.part.package,svg)
    rid=slide.part.relate_to(part,RT.IMAGE);blip=pic._element.xpath('.//a:blip')[0]
    exts=ET.SubElement(blip,'{%s}extLst'%NS_A);ext=ET.SubElement(exts,'{%s}ext'%NS_A,uri='{96DAC541-7B7A-43D3-8B79-37D633B846F1}')
    s=ET.SubElement(ext,'{%s}svgBlip'%NS_ASVG,nsmap={'asvg':NS_ASVG});s.set('{%s}embed'%NS_R,rid)
def build():
    import matplotlib
    from matplotlib.figure import Figure
    from matplotlib import colors
    with tempfile.TemporaryDirectory(prefix='fig05_panels_') as t:
        t=Path(t);os.environ['MPLCONFIGDIR']=str(t/'mpl');sys.dont_write_bytecode=True;sys.path.insert(0,str(S))
        os.environ['DATA_ROOT']=str(OUT/'Data'/'replot');os.environ['OUTPUT_DIR']=str(OUT/'Verification');import plot_set2 as m
        got=[];c=m.plt.close
        m.plt.close=lambda obj=None:got.append(obj) if isinstance(obj,Figure) else None
        try:m.build_fig45('triple',dpi=100,base_png_out=t/'init.png')
        finally:m.plt.close=c
        fig=got[-1];from print_style import apply;apply(fig);assert len(fig.axes)==24 and len(fig.texts)==10 and len(fig.legends)==1
        wpt,hpt=map(lambda x:x*72,fig.get_size_inches());prs=Presentation();prs.slide_width=ipt(wpt);prs.slide_height=ipt(hpt);slide=prs.slides.add_slide(prs.slide_layouts[6])
        handles=[a for a in fig.legends[0].legend_handles if hasattr(a,"get_xydata")]
        specs=[]
        for ln in handles:
            p=ln.get_transform().transform(ln.get_xydata())*72/fig.dpi
            specs.append((float(p[0,0]),float(hpt-p[0,1]),float(p[-1,0]),float(hpt-p[-1,1]),ln.get_linewidth(),colors.to_hex(ln.get_color()),ln._unscaled_dash_pattern[1]))
        full=t/'full.png';fig.savefig(full,dpi=DPI,facecolor='white');target=Image.open(full).convert('RGB');can=Image.new('RGBA',target.size,'white')
        width_px,height_px=target.size
        report=[]
        for index in range(13):
            footer=index==12
            for k,ax in enumerate(fig.axes):ax.set_visible(not footer and k//2==index)
            for k,txt in enumerate(fig.texts):txt.set_visible((k==9 and footer) or (not footer and index%4!=2 and k==((index//4)*3+[0,1,3].index(index%4))))
            for leg in fig.legends:leg.set_visible(footer)
            if footer:
                for ln in handles:ln.set_visible(False)
            name=('Footer Shared axis and legend' if footer else chr(ord('a')+index)+' Panel '+str(index+1))
            src=t/'tile.png';fig.savefig(src,dpi=DPI,transparent=True,facecolor='none',edgecolor='none');im=Image.open(src).convert('RGBA')
            box=im.getchannel('A').getbbox()
            assert box is not None
            box=(max(0,box[0]-5),max(0,box[1]-5),min(width_px,box[2]+5),min(height_px,box[3]+5))
            crop=im.crop(box);can.alpha_composite(crop,(box[0],box[1]))
            # Map the Agg raster crop to original figure points; the fractional final pixel
            # is respected by using the same physical DPI as savefig.
            x,y=box[0]*PT/DPI,box[1]*PT/DPI;w=(box[2]-box[0])*PT/DPI;h=(box[3]-box[1])*PT/DPI
            svgfile=t/'tile.svg';fig.savefig(svgfile,format='svg',transparent=True,facecolor='none',edgecolor='none')
            rt=ET.parse(str(svgfile)).getroot()
            rt.set('viewBox',' '.join('%.8f'%v for v in (x,y,w,h)));rt.set('width','%.8fpt'%w);rt.set('height','%.8fpt'%h)
            paths=len(rt.findall('.//{%s}path'%NS_SVG));txts=len(rt.findall('.//{%s}text'%NS_SVG))
            assert paths>0 and txts>0
            add_panel(slide,fpimg(crop),ET.tostring(rt,encoding='utf-8',xml_declaration=True),(x,y,w,h),name)
            report.append({'name':name,'box_pt':[x,y,w,h],'independent_vector_paths':paths,'svg_text_elements':txts})
        for idx,(x0,y0,x1,y1,lw,clr,dashes) in enumerate(specs):
            ln=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,ipt(x0),ipt(y0),ipt(x1),ipt(y1)); ln.name=['No leakage','Leakage','Channel projection'][idx]+' (editable legend sample)';ln.line.width=Pt(lw);ln.line.color.rgb=RGBColor.from_string(clr[1:].upper())
            if dashes:
                lnx=ln._element.xpath('.//a:ln')[0];dash=ET.SubElement(lnx,'{%s}custDash'%NS_A)
                for d,sp in zip(dashes[::2],dashes[1::2]):ET.SubElement(dash,'{%s}ds'%NS_A,d=str(round(d*100000)),sp=str(round(sp*100000)))
        c(fig);ppt=OUT/'Figure_05_Editable_Panels.pptx';prs.save(ppt)
        # Verify relationships and slide geometry on the actual saved file; the transparent
        # fallback composite is independently compared to a full rendering (except legend strokes).
        pr=Presentation(ppt);assert len(pr.slides)==1 and len(pr.slides[0].shapes)==16
        with ZipFile(ppt) as z:
            assert z.testzip() is None
            svgs=[n for n in z.namelist() if n.endswith('.svg')];assert len(svgs)==13
            root=ET.fromstring(z.read('ppt/slides/slide1.xml'));assert len(root.findall('.//{%s}svgBlip'%NS_ASVG))==13
            assert sum(ET.QName(a).localname=='cxnSp' for a in root.iter())==3
        diff=np.max(np.abs(np.asarray(target,dtype='i2')-np.asarray(can.convert('RGB'),dtype='i2')),axis=2)
        # Deliberately withheld native legend strokes are not a rendering discrepancy.
        for x0,y0,x1,y1,lw,clr,ds in specs:
            xlo=max(0,int(min(x0,x1)*DPI/PT)-8);xhi=min(width_px,int(max(x0,x1)*DPI/PT)+9)
            ylo=max(0,int(min(y0,y1)*DPI/PT)-8);yhi=min(height_px,int(max(y0,y1)*DPI/PT)+9);diff[ylo:yhi,xlo:xhi]=0
        ratio=float((diff>15).mean());assert ratio<0.006,ratio
        data=dict(figure='05',pptx=ppt.name,slides=1,independently_selectable_svg=13,native_editable_legend_samples=3,scope='12 SVG panels + vector shared legend; axes, text, colour contours and traces remain within their SVGs. Numeric point editing uses Source. Raster fallback and section rendering verified; not 12 native Excel charts.',fallback_DPI=DPI,panel_reconstruction_fraction_differing_by_gt_15_levels=ratio,svg_groups=report)
        (OUT/'Verification'/'PPT_validation.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
        print('Figure5 PPT',ppt.stat().st_size,'valid; pixel difference fraction',ratio, 'vector paths',sum(z['independent_vector_paths'] for z in report))
if __name__=='__main__':build()


