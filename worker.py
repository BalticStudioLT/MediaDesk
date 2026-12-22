from library import *
import msvcrt,traceback
LOCK=BASE/'worker.lock'
def acquire():
 f=LOCK.open('a+b');f.seek(0)
 try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
 except OSError:f.close();return None
 return f
def enqueue(c,paths):
 if (BASE/'sample-only').exists():raise ValueError('Sample mode is active')
 n=0
 for path in paths:
  root=allowed(path)
  def walk():
   if root.is_file():yield root;return
   for folder,dirs,files in os.walk(root,followlinks=False):
    dirs[:]=[d for d in dirs if not d.startswith(('$','#','.','@')) and not (Path(folder)/d).is_junction() and not d.endswith(('.hbk','.mediadesk'))]
    for f in files:
     if Path(f).suffix.lower() in EXT:yield Path(folder)/f
  for p in walk():
   if p.suffix.lower() not in EXT or p.is_symlink():continue
   with c:n+=c.execute('insert or ignore into queue values(?,"Waiting","")',(str(p),)).rowcount
 return n
def status(x):
 (BASE/'status.txt').write_text(time.strftime('%H:%M:%S')+'   '+str(x),encoding='utf-8')
def work(device,interval):
 if (BASE/'sample-only').exists():return
 lock=acquire()
 if not lock:return
 c=db()
 with c:c.execute("""update queue set state='Waiting' where state='Running'""")
 try:
  while True:
   check()
   r=c.execute("select path from queue where state='Waiting' order by rowid limit 1").fetchone()
   if not r:status('Queue finished. Check Errors for skipped files.');return
   p=r[0]
   with c:c.execute("update queue set state='Running',message='' where path=?",(p,))
   try:index(c,p,device,interval,notify=status)
   except InterruptedError:
    with c:c.execute("update queue set state='Waiting' where path=?",(p,))
    raise
   except Exception as e:
    with c:c.execute("update queue set state='Error',message=? where path=?",(str(e),p))
    continue
   with c:c.execute("update queue set state='Complete' where path=?",(p,))
 except InterruptedError as e:status(e)
 finally:c.close();lock.close()
if __name__=='__main__':
 try:work(sys.argv[1],int(sys.argv[2]))
 except Exception:status(traceback.format_exc()[-500:]);raise

