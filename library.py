from pathlib import Path
import os,sys,sqlite3,json,subprocess,shutil,time,io,functools,threading,unicodedata,re
BASE=Path(__file__).resolve().parent
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='1')
dlls=[]
for d in (Path(sys.prefix)/'Lib/site-packages/nvidia').glob('*/bin'):
 dlls.append(os.add_dll_directory(str(d)))
 os.environ['PATH']=str(d)+os.pathsep+os.environ['PATH']
import numpy as np
from PIL import Image
MODELS=BASE/'models'
DB=BASE/'Library.sqlite'
STOP=BASE/'pause'
EXT={'.mov','.mp4','.mxf','.mkv','.mts','.m2ts','.avi','.m4v','.wav','.mp3','.m4a','.webm','.flac','.aac'}
def allowed(p):
 p=Path(p).absolute()
 if p.drive.upper() in ('A:','K:') or p.resolve().drive.upper() in ('A:','K:'):raise ValueError('A and K are excluded during editing')
 return p
def run(*a,timeout=180):
 r=subprocess.run(a,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08004000,timeout=timeout)
 if r.returncode:raise RuntimeError(r.stderr.decode(errors='replace')[-500:] or str(a[0])+' failed')
 return r.stdout
def probe(p):
 return json.loads(run('ffprobe','-v','error','-show_format','-show_streams','-of','json',str(allowed(p)),timeout=60))
def db():
 c=sqlite3.connect(DB,timeout=30)
 c.execute('pragma journal_mode=WAL')
 c.executescript('''create table if not exists files(id integer primary key,path text unique collate nocase,bytes integer,modified integer,seconds real,done real default 0,state text,info text);
 create virtual table if not exists words using fts5(fid unindexed,at unindexed,until unindexed,txt, tokenize="unicode61 remove_diacritics 2");
 create table if not exists frames(fid integer,at real,thumb blob,vec blob,primary key(fid,at));
 create table if not exists queue(path text primary key collate nocase,state text,message text);
 ''')
 return c
@functools.lru_cache(2)
def model(kind):
 import onnxruntime as rt
 o=rt.SessionOptions();o.intra_op_num_threads=2;o.inter_op_num_threads=1
 return rt.InferenceSession(str(MODELS/'clip/onnx'/(kind+'_model_quantized.onnx')),o,providers=['CPUExecutionProvider'])
def vector(kind,**x):
 v=model(kind).run(None,x)[0][0];return v/max(float(np.linalg.norm(v)),1e-8)
def textvec(q):
 from tokenizers import Tokenizer
 t=Tokenizer.from_file(str(MODELS/'clip/tokenizer.json'));t.enable_truncation(max_length=77);t.no_padding()
 return vector('text',input_ids=np.array([t.encode(q.lower()).ids],dtype=np.int64))
def frame(p,at):
 data=run('ffmpeg','-v','error','-threads','2','-ss',str(at),'-i',str(p),'-map','0:V:0','-frames:v','1','-vf','scale=448:252:force_original_aspect_ratio=decrease','-q:v','4','-f','image2pipe','-c:v','mjpeg','pipe:1')
 if not data:raise ValueError('Empty video frame')
 return data,picture(data)
def picture(data):
 im=Image.open(io.BytesIO(data)).convert('RGB')
 from PIL import ImageOps
 img=np.array(ImageOps.fit(im,(224,224),method=Image.Resampling.BICUBIC),dtype=np.float32)/255
 x=(img-[.48145466,.4578275,.40821073])/[.26862954,.26130258,.27577711]
 return vector('vision',pixel_values=x.transpose(2,0,1)[None].astype('float32')).astype('float16').tobytes()
@functools.lru_cache(1)
def asr(device):
 from faster_whisper import WhisperModel
 return WhisperModel(str(MODELS/'lt'),device=device,compute_type='int8_float16' if device=='cuda' else 'int8',cpu_threads=4,local_files_only=True)
def words(p,at,length,device,audio=0):
 raw=run('ffmpeg','-v','error','-threads','2','-ss',str(at),'-i',str(p),'-t',str(length),'-map','0:a:'+str(audio),'-vn','-ac','1','-ar','16000','-f','s16le','pipe:1')
 if not raw:return []
 x=np.frombuffer(raw,'<i2').astype('float32')/32768
 if abs(x).max()<.0003:return []
 segs,_=asr(device).transcribe(x,language='lt',beam_size=3,vad_filter=True,condition_on_previous_text=False,temperature=0,word_timestamps=True)
 from vendor.paprika.transcribe_file import build_cues
 out=[]
 for s in segs:
  if not s.text.strip() or s.start>=length:continue
  timed=[dict(w=w.word.strip(),start=at+max(0,w.start),end=at+min(length,w.end)) for w in s.words or [] if w.word.strip() and w.start<length]
  if not timed:out.append((at+s.start,at+min(length,s.end),s.text.strip()))
  else:
   out.extend((x['start'],x['end'],x['text']) for x in build_cues(timed) if x['start']<x['end'])
 return out
def check():
 if STOP.exists():raise InterruptedError('Paused')
 if shutil.disk_usage(BASE).free<8_000_000_000:raise InterruptedError('Index drive below 8 GB free')
def index(c,p,device='cpu',interval=30,limit=None,notify=print):
 p=allowed(p);s=p.stat();info=probe(p)
 video=any(x['codec_type']=='video' and not x.get('disposition',{}).get('attached_pic') for x in info['streams'])
 audios=[i for i in info['streams'] if i['codec_type']=='audio']
 dur=float(info['format']['duration'])
 if dur<=0 or not (video or audios):raise ValueError('No usable video or audio')
 row=c.execute('select id,bytes,modified,done from files where path=?',(str(p),)).fetchone()
 with c:
  if row and row[1:3]!=(s.st_size,s.st_mtime_ns):
   c.execute('delete from frames where fid=?',(row[0],));c.execute('delete from words where fid=?',(row[0],));c.execute('delete from files where id=?',(row[0],));row=None
  if not row:
   fid=c.execute('insert into files(path,bytes,modified,seconds,state,info) values(?,?,?,?,?,?)',(str(p),s.st_size,s.st_mtime_ns,dur,'Ready',json.dumps(info))).lastrowid;start=0
  else:fid,_,_,start=row
 end=min(limit,dur) if limit else dur
 while start<end-.001:
  check();length=min(120,end-start)
  notify(f'{p.name}   {stamp(start)} / {stamp(dur)}')
  results=[]
  for i in range(len(audios)):
   check()
   for a,b,txt in words(p,start,length,device,i):
    results.append((fid,a,b,(f'[Audio {i+1}] ' if len(audios)>1 else '')+txt))
  shots=[]
  if video:
   for sec in range(0,int(np.ceil(length)),interval):
    check();at=start+sec+min(1,(length-sec)*.4)
    if at>=dur:break
    try:shots.append((fid,at,*frame(p,at)))
    except ValueError:
     if sec==0 and length>1:raise
  if (p.stat().st_size,p.stat().st_mtime_ns)!=(s.st_size,s.st_mtime_ns):raise ValueError('Source changed during indexing')
  start+=length
  with c:
   c.executemany('insert into words values(?,?,?,?)',results)
   c.executemany('insert or replace into frames values(?,?,?,?)',shots)
   c.execute('update files set done=?,state=? where id=?',(start,'Complete' if start>=dur-.001 else 'Partial',fid))
def stamp(s):
 s=int(s);return f'{s//3600:02}:{s//60%60:02}:{s%60:02}'
def search(c,q,mode):
 if mode=='Speech':
  terms=' AND '.join('"'+x+'"*' for x in re.findall(r'\w+',q))
  if q and not terms:return []
  return c.execute('select f.path,w.at,w.txt,(select thumb from frames where fid=f.id and at<=w.at+1 order by at desc limit 1) from words w join files f on f.id=w.fid '+('where words match ? order by rank ' if terms else 'order by w.rowid desc ')+'limit 60',(terms,) if terms else ()).fetchall()
 if mode=='Files':return c.execute('select path,0,state||"   "||round(done/60,1)||" / "||round(seconds/60,1)||" min",(select thumb from frames where fid=files.id limit 1) from files where instr(lower(path),lower(?)) order by id desc limit 60',(q,)).fetchall()
 if not q:return c.execute('select path,at,"Frame",thumb from frames join files on fid=id order by frames.rowid desc limit 60').fetchall()
 return visual_search(c,textvec(q))
def visual_search(c,v):
 import heapq
 best=[]
 cur=c.execute('select rowid,vec from frames')
 while a:=cur.fetchmany(2048):
  scores=np.frombuffer(b''.join(r[1] for r in a),dtype='float16').astype('float32').reshape(-1,512)@v
  best=heapq.nlargest(60,best+[(float(sc),r[0]) for sc,r in zip(scores,a)])
 return [c.execute('select path,at,?,thumb from frames join files on fid=id where frames.rowid=?',(f'Visual similarity {sc:.3f}',i)).fetchone() for sc,i in best]

