"""Conservative one-mdat QuickTime/XAVC rewrite. Only video samples are replaced."""
from library import *
import struct,hashlib,tempfile
U=lambda b,i=0:struct.unpack_from('>I',b,i)[0]
P=lambda n:struct.pack('>I',n)
def guard(x,why='Unsupported movie layout'):
 if not x:raise ValueError(why)
def box(t,b):return P(len(b)+8)+t+b
def children(b):
 i=8
 while i<len(b):
  n=U(b,i);guard(8<=n<=len(b)-i);yield b[i:i+n];i+=n
def kind(b):return b[4:8]
def get(b,t):
 a=[v for v in children(b) if kind(v)==t];guard(len(a)==1,'Expected one '+str(t));return a[0]
def change(b,m):
 return box(kind(b),b''.join(m.get(kind(v),v) for v in children(b)))
def unpack(b):
 return [v[0] for v in struct.iter_unpack('>Q' if kind(b)==b'co64' else '>I',b[16:])]
class Track:
 def __init__(self,b):
  self.b=b;md=get(b,b'mdia');self.typ=get(md,b'hdlr')[16:20]
  self.scale=U(get(md,b'mdhd'),20);guard(get(md,b'mdhd')[8]==0)
  st=self.st=get(get(md,b'minf'),b'stbl')
  self.desc=get(st,b'stsd')[20:24]
  guard(U(get(st,b'stsd'),12)==1)
  self.off=unpack(next(x for x in children(st) if kind(x) in (b'stco',b'co64')))
  sc=list(struct.iter_unpack('>III',get(st,b'stsc')[16:]));guard(sc[0][0]==1)
  self.count=[]
  for (i,n,idx),j in zip(sc,[x[0] for x in sc[1:]]+[len(self.off)+1]):
   guard(idx==1 and i<j<=len(self.off)+1 and n>0);self.count.extend([n]*(j-i))
  sz=get(st,b'stsz');self.fixed=U(sz,12);self.total=U(sz,16)
  guard(sum(self.count)==self.total)
  if self.desc==b'in24':
   sd=get(st,b'stsd');guard(sd[32:34]==b'\x00\x01' and U(sd,52)==1 and U(sd,60)==3*int.from_bytes(sd[40:42],'big'),'Unexpected PCM layout')
   self.fixed=U(sd,60)
  self.sizes=None if self.fixed else [v[0] for v in struct.iter_unpack('>I',sz[20:])]
  guard(self.fixed or len(self.sizes)==self.total)
  self.length=[];i=0
  for n in self.count:
   self.length.append(n*self.fixed if self.fixed else sum(self.sizes[i:i+n]));i+=n
  self.gyro=0;self.new=[];self.sha=hashlib.sha256()
 def table(self,video=None):
  co=box(b'co64',P(0)+P(len(self.new))+b''.join(struct.pack('>Q',n) for n in self.new))
  guard(len(self.new)==len(self.off))
  st=self.st
  if video:
   guard(video.total==self.total and self.scale==video.scale and get(video.st,b'stts')==get(self.st,b'stts'),'Frame count or frame timing changed')
   permitted={b'stsd',b'stts',b'stss',b'ctts',b'stsc',b'stsz',b'stco',b'co64',b'sdtp'}
   guard(all(kind(x) in permitted for x in children(st)),'Unknown video sample extensions')
   st=box(b'stbl',b''.join(x for x in children(video.st) if kind(x) in (b'stsd',b'stts',b'stss',b'ctts',b'stsz',b'sdtp'))+get(self.st,b'stsc')+co)
  else:st=change(st,{b'co64':co,b'stco':co})
  md=get(self.b,b'mdia');mi=change(get(md,b'minf'),{b'stbl':st})
  rep={b'mdia':change(md,{b'minf':mi})}
  if video:
   old=get(get(self.b,b'edts'),b'elst');new=get(get(video.b,b'edts'),b'elst')
   guard(len(old)==len(new)==28 and old[8]==new[8]==0 and U(old,12)==U(new,12)==1 and old[24:]==new[24:]==P(65536))
   rep[b'edts']=box(b'edts',old[:20]+new[20:24]+old[24:])
  return change(self.b,rep)
class Movie:
 def __init__(self,p):
  self.p=p;self.atoms=[];self.md=None
  with p.open('rb') as f:
   end=p.stat().st_size
   while f.tell()<end:
    i=f.tell();n,t=struct.unpack('>I4s',f.read(8));h=8
    if n==1:n=int.from_bytes(f.read(8),'big');h=16
    guard(h<=n<=end-i and t in [b'ftyp',b'uuid',b'free',b'wide',b'mdat',b'moov',b'meta'],'Only nonfragmented MOV or Sony XAVC supported')
    if t==b'mdat':
     guard(self.md is None);self.md=(i+h,i+n);self.atoms.append(None);f.seek(i+n)
    else:
     guard(n<128*1024**2 and h==8);f.seek(i);b=f.read(n)
     if t==b'meta' and b'iloc' in b:
      k=b.index(b'iloc');guard(b[k+4:k+18]==bytes.fromhex('0100000044000001000100010000') and b'idat' in b,'External metadata references')
     self.atoms.append(b)
  a=[b for b in self.atoms if b and kind(b)==b'moov'];guard(len(a)==1 and self.md)
  self.moov=a[0];self.tracks=[Track(x) for x in children(self.moov) if kind(x)==b'trak']
  v=[t for t in self.tracks if t.typ==b'vide'];guard(len(v)==1);self.v=v[0]
  guard(len(get(self.v.st,b'stts'))==24,'Variable frame timing unsupported')
  self.order=sorted((o,j,k) for j,t in enumerate(self.tracks) for k,o in enumerate(t.off))
  last=self.md[0]
  for off,j,k in self.order:
   last2=off+self.tracks[j].length[k];guard(last<=off<last2<=self.md[1],'Invalid or shared chunk');last=last2
 def blocks(self):
  with self.p.open('rb') as f:
   for off,j,k in self.order:
    f.seek(off);n=self.tracks[j].length[k];guard(n<512*1024**2)
    b=f.read(n);guard(len(b)==n);yield self.tracks[j],k,b
def write_movie(orig,tmp,out):
 v=tmp.v
 guard(len(tmp.tracks)==1 and not v.fixed and v.total==orig.v.total and v.desc==b'hvc1')
 blocks=iter(tmp.blocks());buf=bytearray();idx=0
 with out.open('xb') as f:
  for a in orig.atoms:
   if not a:break
   if kind(a)!=b'moov':f.write(a)
  pos=f.tell();f.write(P(1)+b'mdat'+bytes(8))
  for t,k,chunk in orig.blocks():
   check()
   if t is orig.v:
    count=t.count[k];n=sum(v.sizes[idx:idx+count]);idx+=count
    while len(buf)<n:buf.extend(next(blocks)[2])
    chunk=bytes(buf[:n]);del buf[:n]
   t.new.append(f.tell());f.write(chunk);t.sha.update(chunk)
   if t.desc==b'rtmd':t.gyro+=gyro(chunk)
  guard(not buf and idx==v.total)
  end=f.tell();f.seek(pos+8);f.write(struct.pack('>Q',end-pos));f.seek(end)
  tracks=iter(t.table(v if t is orig.v else None) for t in orig.tracks)
  f.write(box(b'moov',b''.join(next(tracks) if kind(x)==b'trak' else x for x in children(orig.moov))))
  for a in orig.atoms[orig.atoms.index(None)+1:]:
   if kind(a)!=b'moov':f.write(a)
  f.flush();os.fsync(f.fileno())
def inspect_source(p):
 a=Movie(p);info=probe(p)
 guard(p.suffix.lower() in ('.mov','.mp4') and (any(t.desc==b'rtmd' for t in a.tracks) or info['format'].get('tags',{}).get('make')=='Atomos'),'Preservation mode requires Sony RTMD or Atomos MOV')
 guard(all(t.typ in [b'vide',b'soun',b'meta',b'tmcd'] or t.desc in (b'rtmd',b'tmcd') for t in a.tracks))
 return a,info
def encode(path,directory,crf=20,preset='medium',notify=print):
 p=allowed(path);dest=allowed(directory);s=p.stat()
 guard(dest.is_dir() and 12<=int(crf)<=32 and preset in ['fast','medium','slow'])
 from studio import verify_boxes,check_space
 notify(check_space(dest,p))
 orig,info=inspect_source(p)
 guard(shutil.disk_usage(dest).free>min(2*s.st_size,8*10**9)+10**9,'Insufficient working space')
 notify('Encoding H.265 video only')
 package=dest/(p.stem+'.mediadesk');guard(not package.exists(),'Package already exists')
 with tempfile.TemporaryDirectory(prefix='.md-',dir=dest) as d:
  folder=Path(d);tmp=folder/'temp-video.mov';out=folder/p.name
  guard(out!=tmp)
  cmd=['ffmpeg','-nostdin','-v','error','-xerror','-threads','3','-noautorotate','-i',str(p),'-map','0:v:0','-an','-map_metadata','-1','-write_tmcd','0','-fps_mode','passthrough','-video_track_timescale',str(orig.v.scale),'-c:v','libx265','-preset',preset,'-pix_fmt','yuv420p10le','-tag:v','hvc1','-crf',str(crf),'-x265-params','pools=4:frame-threads=2:log-level=error','-progress','pipe:1',str(tmp)]
  with (folder/'errors.txt').open('wb') as err:
   proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=err,creationflags=0x08004000)
   try:
    for line in proc.stdout:
     if line.startswith(b'frame='):
      check();notify('Encoding  '+line.decode().strip()+' / '+str(orig.v.total))
      guard(shutil.disk_usage(dest).free>2*10**9,'Low disk space')
    guard(proc.wait()==0,'Video encode failed')
   finally:
    if proc.poll() is None:proc.kill();proc.wait()
  notify('Rebuilding with original audio and metadata')
  guard(shutil.disk_usage(dest).free>tmp.stat().st_size+sum(sum(t.length) for t in orig.tracks if t!=orig.v)+10**9,'Insufficient output space')
  write_movie(orig,Movie(tmp),out)
  notify('Validating tracks, frame timing and decoding')
  after=Movie(out);post=probe(out)
  verified=verify_boxes(p,out)
  guard(len(after.tracks)==len(orig.tracks))
  for t,k,b in after.blocks():
   check();t.sha.update(b)
   if t.desc==b'rtmd':t.gyro+=gyro(b)
  report=[]
  for x,y in zip(orig.tracks,after.tracks):
   guard(x.sha.digest()==y.sha.digest() and x.gyro==y.gyro and x.total==y.total and x.scale==y.scale,'Track validation failed')
   if x!=orig.v:guard(x.table()==y.b,'Metadata or audio track changed')
   report.append({'track':y.desc.decode('latin1'),'samples':y.total,'gyro_vectors':y.gyro,'sha256':y.sha.hexdigest(),'copied':x!=orig.v})
  guard(len(info['streams'])==len(post['streams']),'Stream count changed')
  for x,y in zip(info['streams'],post['streams']):
   for k in ('start_time','duration','nb_frames','width','height','sample_rate','channels','avg_frame_rate'):
    if k in x:guard(x[k]==y.get(k),'Changed '+k)
   for k in ('creation_time','timecode'):
    if k in x.get('tags',{}):guard(x['tags'][k]==y.get('tags',{}).get(k),'Changed '+k)
  guard(info['format'].get('tags')==post['format'].get('tags'),'Container tags changed')
  run('ffmpeg','-v','error','-xerror','-threads','3','-i',str(out),'-map','0:v:0','-map','0:a?','-f','null','-',timeout=None)
  guard((s.st_size,s.st_mtime_ns)==(p.stat().st_size,p.stat().st_mtime_ns),'Source changed')
  side=[]
  for q in p.parent.iterdir():
   if q.is_file() and not q.is_symlink() and q.suffix.lower() in ['.xml','.srt','.xmp','.gcsv','.gyroflow','.thm','.lrv','.csv','.json'] and q.stem.lower() in [p.stem.lower(),p.stem.lower()+'m01',p.name.lower()]:
    shutil.copy2(q,folder/q.name);side.append(q.name)
  post['format']['filename']=str(package/p.name)
  (folder/'verification.json').write_text(json.dumps(dict(container_checks=verified,source=info,output=post,tracks=report,sidecars=side,crf=crf,preset=preset,warning='Video recompressed. Original camera descriptors describe acquisition. Test gyro in your editor. Keep original.'),indent=2),encoding='utf8')
  check();tmp.unlink();(folder/'errors.txt').unlink();guard(not package.exists());folder.rename(package)
 return package


def gyro(block):
 # Sony RTMD field E43B, count followed by 6-byte XYZ vectors.
 count=0
 for match in re.finditer(b'\xe4\x3b',block):
  i=match.start()
  if i+12>len(block):continue
  length,n,width=struct.unpack_from('>HII',block,i+2)
  if width==6 and 0<n<=4096 and length==8+6*n and i+4+length<=len(block):count+=n
 return count
def check():
 if (BASE/'cancel-copy').exists():raise InterruptedError('Copy cancelled')


