"""Read the original PPTX package without changing it; retain ordered slide evidence."""
import hashlib
import json
import posixpath
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
SOURCE=ROOT/'BMAD讲义+作业.pptx'
PAGES=ROOT/'.analysis/course-requirements-20261205/teacher-pages'
PAGES.mkdir(parents=True,exist_ok=True)
NS={'p':'http://schemas.openxmlformats.org/presentationml/2006/main',
    'a':'http://schemas.openxmlformats.org/drawingml/2006/main',
    'r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}

def relationships(z, part):
    relpath=posixpath.join(posixpath.dirname(part),'_rels',posixpath.basename(part)+'.rels')
    if relpath not in z.namelist(): return {}
    return {r.attrib['Id']:r.attrib for r in ET.fromstring(z.read(relpath))}

def paragraphs(node):
    return [
        ''.join(t.text or '' for t in p.findall('.//a:t',NS)) for p in node.findall('.//a:p',NS)]

slides=[]
with ZipFile(SOURCE) as z:
    presentation=ET.fromstring(z.read('ppt/presentation.xml'))
    rels=relationships(z,'ppt/presentation.xml')
    for number,item in enumerate(presentation.findall('p:sldIdLst/p:sldId',NS),1):
        part=posixpath.normpath(posixpath.join('ppt',rels[item.attrib['{'+NS['r']+'}id']]['Target']))
        slide=ET.fromstring(z.read(part)); objects=[]
        tree=slide.find('p:cSld/p:spTree',NS)
        for obj in tree:
            texts=paragraphs(obj)
            info=obj.find('.//p:cNvPr',NS)
            if texts or obj.tag.endswith('pic'):
                objects.append(dict(object_id=info.attrib.get('id') if info is not None else None,
                    name=info.attrib.get('name') if info is not None else None,
                    tag=obj.tag.rsplit('}',1)[-1],paragraphs=texts,
                    image_ids=[b.attrib.get('{'+NS['r']+'}embed') for b in obj.findall('.//a:blip',NS)]))
        notes=[]; image_files=[]
        slide_rels=relationships(z,part)
        for obj in objects:
            for rid in obj['image_ids']:
                rel=slide_rels[rid]
                target=posixpath.normpath(posixpath.join(posixpath.dirname(part),rel['Target']))
                filename=f'original-slide-{number:02d}-{len(image_files)+1}'+Path(target).suffix
                (PAGES/filename).write_bytes(z.read(target))
                image_files.append(dict(file=str(PAGES/filename),package_part=target,sha256=hashlib.sha256(z.read(target)).hexdigest(),object_id=obj['object_id']))
        for rel in slide_rels.values():
            if rel.get('Type','').endswith('/notesSlide'):
                target=posixpath.normpath(posixpath.join(posixpath.dirname(part),rel['Target']))
                notes=paragraphs(ET.fromstring(z.read(target)))
        slides.append(dict(slide_number=number,xml_part=part,presentation_slide_id=item.attrib['id'],
            hidden=slide.attrib.get('show')=='0',objects=objects,
            paragraphs=paragraphs(slide),notes=notes,original_images=image_files))
result=dict(source=str(SOURCE),source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            slide_count=len(slides),method='Original OOXML package; ordered by presentation relationships. No python-pptx or slide authoring.',slides=slides)
(OUT/'teacher-slides.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(OUT/'teacher-slides.txt').write_text('\n\n'.join(
    f'=== SLIDE {s["slide_number"]} ({s["xml_part"]}) ===\n'+'\n'.join(s['paragraphs'])+
    '\n[NOTES]\n'+'\n'.join(s['notes']) for s in slides),encoding='utf-8')
print(json.dumps(dict(slides=len(slides),sha256=result['source_sha256']),ensure_ascii=True))
for s in slides:
    print(f'{s["slide_number"]}: images={len(s["original_images"])} '+ ' | '.join(p for p in s['paragraphs'] if p)[:200])
