"""Local library extensions. No media is moved or removed."""
from library import *
from vendor.onekey import isobmf
from vendor.indexer import disk_space
from vendor.indexer.chunks import build_search_chunks
from vendor.paprika.transcribe_file import build_cues
from fractions import Fraction
from datetime import date
import calendar,csv,hashlib,xml.etree.ElementTree as ET,tempfile,itertools
SAMPLE=BASE/'sample-only'
def setup(c):
 c.executescript('''create table if not exists shots(id integer primary key autoincrement,path text,at real,until real,note text);
 create table if not exists holds(path text primary key,delivery text,months integer);
 create table if not exists labels(digest text primary key,description text);
 create table if not exists ocr(digest text primary key,txt text);
 create table if not exists fingerprint(path text primary key,n integer,modified integer,length real,seq blob,thumb blob);
 create table if not exists found(a text,b text,score real,exact integer, primary key(a,b));
 create table if not exists reviewed(path text primary key,decision text);''')
def props(c,path):
 data=c.execute('select seconds,done,info from files where path=?',(path,)).fetchone()
 if not data:raise ValueError('File not in catalog')
 length,done,raw=data
 info=json.loads(raw);streams=info['streams'];v=next((x for x in streams if x['codec_type']=='video'),{})
 fps=Fraction(v.get('r_frame_rate','25/1')) if v.get('r_frame_rate') not in ('0/0',None) else Fraction(25)
 if fps>120 or fps<1:fps=Fraction(25)
 tc=next((s['tags']['timecode'] for s in streams if s.get('tags',{}).get('timecode')),info['format'].get('tags',{}).get('timecode','00:00:00:00'))
 return length,done,v,fps,tc,[x for x in streams if x['codec_type']=='audio']
def tcframes(tc,fps):
 h,m,s,f=map(int,re.split('[:;]',tc));rate=round(fps)
 n=((h*3600+m*60+s)*rate)+f
 if ';' in tc:
  if rate not in (30,60):raise ValueError('Unsupported drop frame timecode')
  n-=(rate//15)*(60*h+m-(60*h+m)//10)
 return n
def rt(n):return str(Fraction(n))+'s'
def timeline(c,dest,shots):
 if not shots:raise ValueError('Add moments to Selects first.')
 root=ET.Element('fcpxml',version='1.8');res=ET.SubElement(root,'resources')
 assets={};formats={};frames=0
 for p,_,_,_ in shots:
  if p in assets:continue
  length,done,v,f,tc,a=props(c,p)
  if not v:raise ValueError('Select video clips for this timeline')
  key=(v['width'],v['height'],f)
  if key not in formats:
   fmt=formats[key]='f'+str(len(formats)+1)
   ET.SubElement(res,'format',id=fmt,frameDuration=rt(1/f),width=str(key[0]),height=str(key[1]))
  start=tcframes(tc,f)/f
  ident='a'+str(len(assets)+1);assets[p]=(ident,f,start,done)
  node=ET.SubElement(res,'asset',id=ident,name=Path(p).name,src=Path(p).as_uri(),format=formats[key],start=rt(start),duration=rt(round(length*f)/f),hasVideo='1',hasAudio=str(int(bool(a))))
  if a:node.attrib.update(audioSources=str(len(a)),audioChannels=str(sum(x.get('channels',1) for x in a)),audioRate=str(a[0].get('sample_rate','48000')))
 project=ET.SubElement(ET.SubElement(ET.SubElement(root,'library'),'event',name='MediaDesk'),'project',name=Path(dest).stem)
 rate=next(iter(assets.values()))[1]
 seq=ET.SubElement(project,'sequence',format='f1',tcStart='0s',tcFormat='NDF',audioLayout='stereo',audioRate='48k')
 spine=ET.SubElement(seq,'spine')
 for p,t,end,txt in shots:
  ident,f,start,done=assets[p]
  if not 0<=t<end<=done+.0001:raise ValueError('Select is outside indexed footage')
  at=round(t*f)/f+start;n=max(1,round((end-t)*rate))
  clip=ET.SubElement(spine,'asset-clip',ref=ident,name=Path(p).name,offset=rt(frames/rate),start=rt(at),duration=rt(n/rate))
  ET.SubElement(clip,'marker',start=rt(at),duration=rt(1/f),value=txt[:180] or 'MediaDesk')
  frames+=n
 seq.set('duration',rt(frames/rate));ET.indent(root)
 with Path(dest).open('xb') as f:f.write(b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n'+ET.tostring(root,encoding='utf-8'))
def subtitle_time(t,sep):
 n=round(t*1000);return stamp(n//1000)+sep+f'{n%1000:03d}'
def export_text(c,path,dest):
 length,done,v,fps,tc,a=props(c,path)
 rows=c.execute('select at,until,txt from words join files on files.id=fid where path=? order by at',(path,)).fetchall()
 if not rows:raise ValueError('No detected speech in the indexed portion.')
 seg=[];cues=[]
 for i,(start,end,text) in enumerate(rows):
  seg.append(dict(id=i,start=start,end=end,text=text))
  terms=text.split();step=(end-start)/max(1,len(terms))
  if end<=start:continue
  if len(text)<=84 and end-start<=6:cues.append(dict(start=start,end=end,lines=build_cues([dict(w=text,start=start,end=end)])[0]['lines']))
  else:cues.extend(build_cues([dict(w=w,start=start+j*step,end=start+(j+1)*step) for j,w in enumerate(terms)]))
 stem=Path(path).stem;folder=Path(dest)/(stem+' - transcript')
 folder.mkdir()
 def dump(ext,obj):(folder/(stem+ext)).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
 for ext,sep in [('srt',','),('vtt','.')]:
  chunks=[f"{i}\n{subtitle_time(x['start'],sep)} --> {subtitle_time(x['end'],sep)}\n"+'\n'.join(x['lines']) for i,x in enumerate(cues,1)]
  (folder/(stem+'.'+ext)).write_text(('WEBVTT\n\n' if ext=='vtt' else '')+'\n\n'.join(chunks)+'\n',encoding='utf8')
 extra=dict(indexed_seconds=done,source_seconds=length,partial=done<length-.001,language='lt',segments=seg)
 dump('.transcript.json',dict(video=path,language_probability=None,**extra))
 dump('.transcription.json',dict(name=stem,audio_file_path=path,timeline_fps=float(fps),timeline_start_tc=tc,**extra))
 descriptions=scene_info(c,path)
 dump('.metadata.json',dict(video=path,frames=descriptions,search_chunks=build_search_chunks(extra,dict(frames=descriptions),15),indexed_seconds=done,source_seconds=length))
 return folder
def match_picture(c,raw):
 vec=np.frombuffer(picture(raw),dtype=np.float16).astype('float32')
 return visual_search(c,vec)
def same_scene(c,path,t):
 row=c.execute('select vec from frames join files on files.id=fid where path=? order by abs(at-?) limit 1',(path,t)).fetchone()
 if not row:raise ValueError('No indexed images for this file')
 return visual_search(c,np.frombuffer(row[0],dtype=np.float16).astype('float32'))
def ocr_search(c,q):
 data=[]
 for p,t,jpg in c.execute('select path,at,thumb from frames join files on files.id=fid'):
  result=c.execute('select txt from ocr where digest=?',(hashlib.sha256(jpg).hexdigest(),)).fetchone()
  if result and result[0] and q.casefold() in result[0].casefold():data.append((p,t,result[0],jpg))
  if len(data)==60:break
 return data
def scan_text(c):
 import base64
 count=0;seen=0
 with tempfile.TemporaryDirectory(dir=BASE) as td:
  def process(batch):
   if not batch:return 0
   output=run('powershell.exe','-NoProfile','-NonInteractive','-File',str(BASE/'read_frames.ps1'),td,timeout=300)
   rows=json.loads(output.decode('utf-8-sig'))
   if set(rows)!=set(batch):raise ValueError('Incomplete OCR batch')
   with c:c.executemany('insert or replace into ocr values(?,?)',rows.items())
   for key in batch:(Path(td)/(key+'.jpg')).unlink()
   return sum(bool(x) for x in rows.values())
  batch=set()
  for jpg, in c.execute('select thumb from frames'):
   key=hashlib.sha256(jpg).hexdigest()
   if c.execute('select 1 from ocr where digest=?',(key,)).fetchone():continue
   (Path(td)/(key+'.jpg')).write_bytes(jpg);batch.add(key);seen+=1
   if len(batch)>=128:count+=process(batch);batch.clear()
  count+=process(batch)
 return f'OCR processed {seen} new thumbnails. Detected text in {count}.'
def extra_facts(p):
 return dict(track_flags=isobmf.track_flags(p),uuid=[dict(location=where,identifier=ident.hex(),sha256=hashlib.sha256(b).hexdigest()) for where,ident,b in isobmf.extract_uuid_boxes(p)])
def verify_boxes(src,out):
 a=extra_facts(src);b=extra_facts(out)
 if a!=b:raise ValueError('1KeyTranscoder check found different UUID data or track flags')
 return b
def inspect_package(p):
 from preserve import Movie,gyro
 p=allowed(p);m=Movie(p);facts=extra_facts(p)
 for t,k,chunk in m.blocks():
  t.sha.update(chunk)
  if t.desc==b'rtmd':t.gyro+=gyro(chunk)
 report=json.loads((p.parent/'verification.json').read_text(encoding='utf8'))
 if len(m.tracks)!=len(report['tracks']):raise ValueError('Track count changed')
 for t,r in zip(m.tracks,report['tracks']):
  if t.sha.hexdigest()!=r['sha256'] or t.gyro!=r.get('gyro_vectors',0) or t.total!=r['samples']:raise ValueError('Sample content changed')
 if 'container_checks' in report and facts!=report['container_checks']:raise ValueError('Container check failed')
 return f"{p.name}   ·   {len(m.tracks)} track hashes matched   ·   {len(facts['uuid'])} UUID boxes   ·   {sum(t.gyro for t in m.tracks):,} gyro readings"
def check_space(folder,p):
 return disk_space.transcode_space_check(folder,[p])['message']
def review_date(d,m):
 if not m:return 'Keep'
 v=date.fromisoformat(d);y,k=divmod(v.year*12+v.month-1+m,12)
 return date(y,k+1,min(v.day,calendar.monthrange(y,k+1)[1])).isoformat()
def fingerprint(c,p):
 p=allowed(p);s=p.stat()
 row=c.execute('select length,seq,thumb from fingerprint where path=? and n=? and modified=?',(str(p),s.st_size,s.st_mtime_ns)).fetchone()
 if row:return row
 length=float(probe(p)['format']['duration'])
 seq=[]
 for part in [.09,.29,.49,.69,.89]:
  raw=run('ffmpeg','-v','error','-threads','2','-ss',str(length*part),'-i',str(p),'-map','0:V:0','-frames:v','1','-vf','scale=256:144','-q:v','3','-c:v','mjpeg','-f','image2pipe','pipe:1')
  if part==.49:thumb=raw
  seq.append(Image.open(io.BytesIO(raw)).convert('L').resize((24,16),Image.Resampling.LANCZOS).tobytes())
 seq=b''.join(seq)
 if p.stat().st_mtime_ns!=s.st_mtime_ns:raise ValueError('File changed during scan')
 with c:c.execute('insert or replace into fingerprint values(?,?,?,?,?,?)',(str(p),s.st_size,s.st_mtime_ns,length,seq,thumb))
 return length,seq,thumb
def previews():
 config=BASE/'sample-previews.json'
 if not config.exists():return []
 names=json.loads(config.read_text(encoding='utf-8-sig'))
 return [BASE.parent/name for name in names if Path(name).name==name and Path(name).suffix.lower()=='.mp4']
def compare(c,paths):
 paths=list(dict.fromkeys(allowed(p).resolve() for p in paths))
 if (BASE/'sample-only').exists() and not set(paths)<=set(p.resolve() for p in previews()):raise ValueError('Sample mode only')
 clips=sorted([(fingerprint(c,p),p) for p in paths],key=lambda x:x[0][0])
 found=[];hashes={}
 for i,((n,x,_),p) in enumerate(clips):
  for (m,y,_),q in clips[i+1:]:
   if m-n>max(.1,.005*n):break
   diff=abs(np.frombuffer(x,'uint8').astype('float32')-np.frombuffer(y,'uint8')).reshape(5,-1).mean(axis=1)
   if diff.max()>10 or diff.mean()>5:continue
   exact=False
   if p.stat().st_size==q.stat().st_size:
    for u in (p,q):
     if u not in hashes:hashes[u]=isobmf.sha256_file(u)
    exact=hashes[p]==hashes[q]
   found.append((str(p),str(q),float(100*(1-diff.mean()/255)),int(exact)))
 with c:
  c.execute('delete from found');c.executemany('insert into found values(?,?,?,?)',found)
 return len(found)

LABELS=['stage performance','concert audience','person speaking into microphone','guitar player','musicians','restaurant interior','people eating','interview','crowd outdoors','aerial view','camera operator','city streets','forest','lake','wedding','farm tractor','dancers','black screen','title graphic','wide shot of buildings','sports','road traffic','fireworks','studio lighting','close-up face']
@functools.lru_cache(1)
def vocabulary():
 return np.stack([textvec('a photo of '+x) for x in LABELS])
def tag_library(c):
 count=0
 for jpg,vec in c.execute('select thumb,vec from frames'):
  key=hashlib.sha256(jpg).hexdigest()
  if c.execute('select 1 from labels where digest=?',(key,)).fetchone():continue
  scores=vocabulary()@np.frombuffer(vec,'float16').astype('float32')
  tags=[LABELS[i] for i in np.argsort(-scores)[:2] if scores[i]>=.20]
  with c:c.execute('insert or replace into labels values(?,?)',(key,', '.join(tags)))
  count+=1
 return f'{count} new frames tagged locally. Suggested labels can be wrong.'
def scene_info(c,path):
 a=[]
 for at,jpg in c.execute('select at,thumb from frames join files on files.id=fid where path=? order by at',(path,)):
  key=hashlib.sha256(jpg).hexdigest()
  tags,txt=c.execute('select (select description from labels where digest=?),(select txt from ocr where digest=?)',(key,key)).fetchone()
  a.append({'time':at,'description':' · '.join(x for x in (tags,txt) if x)})
 return a
def combined(c,q):
 speech,_,visual=q.partition('|');v=textvec(visual.strip()) if visual.strip() else None
 terms=' AND '.join('"'+x+'"*' for x in re.findall(r'\w+',speech))
 rows=c.execute('select path,fid,at,until,txt from words join files on fid=files.id '+('where words match ? ' if terms else '')+'order by rank limit 2000',(terms,) if terms else ())
 import heapq
 best=[]
 for i,(p,fid,a,b,t) in enumerate(rows):
  imgs=c.execute('select at,thumb,vec from frames where fid=? and at between ? and ? order by abs(at-?) limit 10',(fid,a-15,b+15,(a+b)/2))
  options=[(float(v@np.frombuffer(vec,"float16").astype("float32")) if v is not None else -abs(st-(a+b)/2),st,jpg) for st,jpg,vec in imgs]
  if not options and v is not None:continue
  sc,st,jpg=max(options) if options else (0,a,None)
  tag=(c.execute('select description from labels where digest=?',(hashlib.sha256(jpg).hexdigest(),)).fetchone() if jpg else None)
  desc=(tag[0] if tag and tag[0] else 'frame')+' @ '+stamp(st)
  summary=t+('   ·   '+desc if jpg else '')
  heapq.heappush(best,(sc if v is not None else 0,-i,p,a,summary,jpg))
  if len(best)>60:heapq.heappop(best)
 return [r[2:] for r in sorted(best,reverse=True)]
