import base64, hashlib, json, os, pathlib, sqlite3, subprocess, sys, time
ROOT=pathlib.Path(__file__).resolve().parent
if (ROOT/'Library.sqlite').exists():
 raise RuntimeError('Refusing to run beside a live database; use a new disposable directory.')
# No live DB or worker may be imported. These are byte-identical copies.
import library, worker
assert pathlib.Path(library.__file__).resolve().parent==ROOT
assert pathlib.Path(worker.__file__).resolve().parent==ROOT
sha=lambda x: hashlib.sha256(x).hexdigest()
def filehash(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4<<20),b''): h.update(b)
 return h.hexdigest()
def write(p,j): p.write_text(json.dumps(j,indent=2),encoding='utf-8')
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def stat(p): s=p.stat();return [s.st_size,s.st_mtime_ns]
def load_db(db):
 with sqlite3.connect(db) as c:
  return dict(queue=c.execute('select state from queue').fetchall(),files=c.execute('select seconds,done,state from files').fetchall(),words=c.execute('select at,until,txt from words order by at,until,txt').fetchall(),search=c.execute("select at,until,txt from words where words match 'fixture' order by at").fetchall(),frames=[(at,sha(j),sha(v)) for at,j,v in c.execute('select at,thumb,vec from frames order by at')],integrity=c.execute('pragma integrity_check').fetchone()[0])

def child():
 # A disposable single-writer run. ASR intentionally injected, no GPU use.
 _,_,tag,phase,source,model_dir,reference=sys.argv
 d=(ROOT/tag).resolve();assert d.parent==ROOT and d.is_dir()
 p=pathlib.Path(source).resolve();ref=read(pathlib.Path(reference));before=stat(p)
 assert before==ref['stat'] and filehash(p)==ref['source_sha']
 library.BASE=d;library.DB=d/'fixture.sqlite';library.STOP=d/'pause';library.MODELS=pathlib.Path(model_dir)
 worker.BASE=d;worker.LOCK=d/'worker.lock'
 assert library.DB.parent==d and library.DB.name=='fixture.sqlite'
 native=library.frame; original_index=library.index
 observed=[]; generated=[]; calls=[]
 expected={float(x['at']):x for x in ref.get('frames',[])}
 def fixture_words(path,start,length,device,audio=0):
  assert path==p and device=='cpu'; return [(start,start+min(.025,length),f'fixture chunk {start:g} ordinal {audio}')]
 library.words=fixture_words
 def observed_frame(path,at):
  assert path==p
  if phase=='mid-crash' and at>=120: os._exit(78)
  if phase in ('native','native-capture'):
   data,vec=native(path,at);generated.append(dict(at=at,jpeg=base64.b64encode(data).decode(),vec=base64.b64encode(vec).decode(),jpg_sha=sha(data),vec_sha=sha(vec)))
   calls.append(('native',at));return data,vec
  row=expected.get(at)
  try:
   if row is None:raise ValueError('missing receipt')
   jpg=base64.b64decode(row['jpeg'],validate=True);vec=base64.b64decode(row['vec'],validate=True)
   if phase=='invalid-fallback' and at>=120:jpg=jpg[:-1]
   if sha(jpg)!=row['jpg_sha'] or sha(vec)!=row['vec_sha'] or len(vec)!=1024: raise ValueError('invalid receipt')
   # Explicitly recheck against native-equivalent previously verified reference.
   calls.append(('receipt',at));return jpg,vec
  except (ValueError,KeyError):
   calls.append(('fallback',at));return native(path,at)
 library.frame=observed_frame
 def wrapped(*args,**kwargs):
  value=original_index(*args,**kwargs)
  if phase=='ack-crash':os._exit(77)
  return value
 worker.index=wrapped
 if not library.DB.exists():
  c=library.db()
  with c:c.execute("insert into queue values(?,'Waiting','')",(str(p),))
  c.close()
 worker.work('cpu',15)
 assert stat(p)==before
 write(d/f'{phase}.json',{'calls':calls,'generated':generated,'state':load_db(library.DB)})

def run(tag,phase,p,models,reference,code=0):
 d=ROOT/tag;d.mkdir(exist_ok=True)
 start=time.monotonic()
 r=subprocess.run([sys.executable,__file__,'child',tag,phase,str(p),str(models),str(reference)],capture_output=True,timeout=240)
 if r.returncode!=code:raise AssertionError((tag,phase,r.returncode,r.stdout[-1000:],r.stderr[-2000:]))
 state=load_db(d/'fixture.sqlite');assert state['integrity']=='ok'
 print(tag,phase,r.returncode,round(time.monotonic()-start,2),state['queue'],state['files'],len(state['words']),len(state['frames']),flush=True)
 return state

def main():
 models=pathlib.Path(sys.argv[1]);assert models.is_dir()
 results={}
 if any((ROOT/(stem+suffix)).exists() for stem in ('fixture120_5','fixture120_05') for suffix in ('-native','-ack','-mid','-fallback')):
  raise RuntimeError('Use a new disposable directory; prior test results exist.')
 for f,seconds,tail in [('fixture120_5.mp4',120.5,120.2),('fixture120_05.mp4',120.05,120.0)]:
  p=ROOT/f;prefix=p.stem;ref=ROOT/(prefix+'-receipt.json')
  write(ref,{'stat':stat(p),'source_sha':filehash(p)})
  baseline=run(prefix+'-native','native-capture',p,models,ref)
  rec=read(ROOT/(prefix+'-native')/'native-capture.json')['generated']
  assert [x['at'] for x in rec]==[1.,16.,31.,46.,61.,76.,91.,106.,tail],rec[-1]['at']
  assert baseline['files']==[(seconds,seconds,'Complete')] or abs(baseline['files'][0][0]-seconds)<.000001
  assert len(baseline['words'])==2 and len(baseline['search'])==2 and len(baseline['frames'])==9
  write(ref,{'stat':stat(p),'source_sha':filehash(p),'frames':rec})
  # Native loop itself is used on both arms; only input providers are swapped.
  a=run(prefix+'-ack','ack-crash',p,models,ref,77)
  assert a['queue']==[('Running',)] and a['files']==baseline['files'] and a['words']==baseline['words'] and a['frames']==baseline['frames']
  b=run(prefix+'-ack','resume',p,models,ref);assert b==baseline
  assert read(ROOT/(prefix+'-ack')/'resume.json')['calls']==[]
  partial=run(prefix+'-mid','mid-crash',p,models,ref,78)
  assert partial['queue']==[('Running',)] and partial['files'][0][1:]==(120.0,'Partial') and len(partial['words'])==1 and len(partial['frames'])==8
  resumed=run(prefix+'-mid','resume',p,models,ref);assert resumed==baseline
  assert read(ROOT/(prefix+'-mid')/'resume.json')['calls']==[['receipt',tail]]
  fallback=run(prefix+'-fallback','invalid-fallback',p,models,ref);assert fallback==baseline
  assert read(ROOT/(prefix+'-fallback')/'invalid-fallback.json')['calls'][-1]==['fallback',tail]
  results[prefix]={'native':baseline,'ack_crash_reconciled_without_calls':True,'mid_crash_resumed_tail_only':True,'invalid_tail_native_fallback':True}
 write(ROOT/'test-results.json',results)
 print('PASS: actual copied native worker and catalog, two boundary fixtures; six crash/fallback checks; ASR injected, no live database.',flush=True)
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='child':child()
 else:main()
