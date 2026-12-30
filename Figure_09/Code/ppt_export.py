"""Export the publication layout as eight independent SVG parts with PNG fallbacks.
The companion PowerPoint template retains the four native editable data charts.
"""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as ET
from matplotlib.transforms import Bbox
from PIL import Image

def export(fig, output, jpg, template, W, H):
    regions=[
        (0,0,245,154,'(a) Stacked magnetic attribute maps'),
        (245,0,W,154,'(b) Multi-profile peak delineation: |Hy| and Gzy'),
        (0,154,W,187,'Attribute, path, and interval keys'),
        (0,187,133,374,'(c) Along-dam amplitude'),
        (133,187,239,374,'(d) Vertical amplitude'),
        (239,187,350,374,'(e) Along-dam amplitude gradient'),
        (350,187,W,374,'(f) Logarithmic tipper gradient'),
        (0,374,W,H,'Along-dam distance axis'),
    ]
    fig.canvas.draw()
    renderer=fig.canvas.get_renderer()
    artists=[a for a in fig.get_children() if a is not fig.patch and a.get_visible()]
    # Cache extents in display coordinates before temporarily hiding elements.
    boxes=[]
    for a in artists:
        try: bb=a.get_tightbbox(renderer)
        except (AttributeError,ValueError): bb=None
        boxes.append(bb)
    img=Image.open(jpg).convert('RGB')
    slide='ppt/slides/slide1.xml'
    ns={'p':'http://schemas.openxmlformats.org/presentationml/2006/main',
        'a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
    with ZipFile(template) as src, ZipFile(output,'w',compression=ZIP_DEFLATED,compresslevel=5) as dest:
        root=ET.fromstring(src.read(slide))
        pics=root.findall('.//p:spTree/p:pic',ns)
        assert len(pics)==len(regions)==8
        for member in src.infolist():
            if not member.filename.startswith('ppt/media/') and member.filename!=slide:
                dest.writestr(member,src.read(member))
        for idx, ((x0,y0,x1,y1,name),pic) in enumerate(zip(regions,pics),1):
            sel=Bbox.from_extents(x0/W,(H-y1)/H,x1/W,(H-y0)/H).transformed(fig.transFigure)
            for a,bb in zip(artists,boxes):
                # An axis can contain nested legends and special paths; take its complete SVG group.
                if bb is not None and not Bbox.overlaps(sel,bb): a.set_visible(False)
            sv=BytesIO()
            try:
                fig.savefig(sv,format='svg',dpi=420,pad_inches=0,
                            bbox_inches=Bbox.from_extents(x0/72,(H-y1)/72,x1/72,(H-y0)/72))
            finally:
                for a in artists: a.set_visible(True)
            dest.writestr('ppt/media/layer_%02d.svg'%idx,sv.getvalue())
            scale_x,scale_y=img.width/W,img.height/H
            crop=img.crop((round(x0*scale_x),round(y0*scale_y),round(x1*scale_x),round(y1*scale_y)))
            crop=crop.resize((max(1,round((x1-x0)*5)),max(1,round((y1-y0)*5))),Image.Resampling.LANCZOS)
            png=BytesIO();crop.save(png,format='PNG',optimize=True)
            dest.writestr('ppt/media/image%d.png'%idx,png.getvalue())
            pic.find('p:nvPicPr/p:cNvPr',ns).set('name',name)
            xf=pic.find('p:spPr/a:xfrm',ns)
            off=xf.find('a:off',ns); size=xf.find('a:ext',ns)
            off.set('x',str(round(x0*12700)));off.set('y',str(round(y0*12700)))
            size.set('cx',str(round(x1*12700)-round(x0*12700)))
            size.set('cy',str(round(y1*12700)-round(y0*12700)))
        dest.writestr(slide,ET.tostring(root,xml_declaration=True,encoding='utf-8',standalone=True))
