from worker import *
from studio import *
import panels
import tkinter as tk
from tkinter import ttk,filedialog as fd,messagebox as msg
from PIL import ImageTk
import csv,queue
root=tk.Tk();root.title('MediaDesk   /   Studio');root.geometry('1210x795');root.minsize(1000,700)
BG='#10191e';PANEL='#1b2a31';INK='#f0f5f4';MUTED='#aabec3';MINT='#67e3bc'
root.configure(bg=BG);root.option_add('*Font','{Segoe UI} 10')
style=ttk.Style();style.theme_use('clam')
style.configure('Treeview',background=PANEL,foreground=INK,fieldbackground=PANEL,borderwidth=0,rowheight=64,font=('Segoe UI',10))
style.configure('Treeview.Heading',background=BG,foreground=MUTED,padding=7,borderwidth=0)
style.map('Treeview',background=[('selected','#28574f')],foreground=[('selected',INK)])
def frame(parent=root,**kw):
 x=tk.Frame(parent,bg=BG);x.pack(fill='x',**kw);return x
def label(p,s='',size=10,col=INK,**kw):
 x=tk.Label(p,text=s,bg=BG,fg=col,font=('Segoe UI',size,'bold' if size>12 else 'normal'),anchor='w',justify='left',**kw);x.pack(side='left',padx=5);return x
def btn(p,s,fn,on=False):
 x=tk.Button(p,text=s,command=fn,bg=MINT if on else PANEL,fg=BG if on else INK,activebackground='#9de9d2',activeforeground=BG,relief='flat',bd=0,padx=13,pady=8,cursor='hand2');x.pack(side='left',padx=4);return x
def combo(p,vals,width=10):
 x=ttk.Combobox(p,values=vals,state='readonly',width=width);x.current(0);x.pack(side='left',padx=5,ipady=4);return x
def entry(p):
 x=tk.Entry(p,bg=PANEL,fg=INK,insertbackground=INK,relief='flat',font=('Segoe UI',12));x.pack(side='left',fill='x',expand=True,ipady=7,padx=5);return x
c=db();setup(c);events=queue.Queue();busy=False;copying=False
def async_task(fn,after):
 def job():
  try:events.put((after,fn()))
  except Exception as e:events.put((failure,str(e)))
 threading.Thread(target=job,daemon=True).start()
def failure(s):
 global busy,copying
 busy=False;copying=False;notice.set('Stopped   ·   '+s[:115]);msg.showerror('MediaDesk',s)
def poll():
 while not events.empty():
  f,v=events.get()
  try:f(v)
  except Exception as e:failure(str(e))
 root.after(100,poll)
head=frame(padx=22,pady=16);label(head,'MediaDesk',21);label(head,'    SAMPLE MODE' if SAMPLE.exists() else '    LOCAL ARCHIVE',10,MINT)
stats=label(head,'',11,MUTED);stats.pack_forget();stats.pack(side='right',padx=6)
nav=frame(padx=22);pages=[];tabs=[]
def page(i):
 for n,x in enumerate(pages):
  x.pack_forget();tabs[n].config(bg=MINT if n==i else PANEL,fg=BG if n==i else INK)
 pages[i].pack(fill='both',expand=True,padx=23,pady=12)
for i,n in enumerate(['Search library','Index queue','Preserve camera data','Selects','Duplicates','Archive']):
 tabs.append(btn(nav,n,lambda i=i:page(i)));pages.append(tk.Frame(root,bg=BG))
notice=tk.StringVar(value='Local only   ·   No background indexing starts when you open this app.')
tk.Label(root,textvariable=notice,bg=PANEL,fg=MINT,anchor='w',padx=24,pady=9).pack(side='bottom',fill='x')
def table(page,cols):
 holder=tk.Frame(page,bg=BG);holder.pack(fill='both',expand=True,pady=5)
 t=ttk.Treeview(holder,columns=[x[0] for x in cols],show='tree headings',selectmode='browse')
 sb=ttk.Scrollbar(holder,command=t.yview);sb.pack(side='right',fill='y');t.config(yscrollcommand=sb.set)
 t.column('#0',width=114,stretch=False);t.heading('#0',text='PREVIEW')
 for title,width,stretch in cols:t.column(title,width=width,stretch=stretch);t.heading(title,text=title,anchor='w')
 t.pack(fill='both',expand=True);return t
home,jobs,copy=pages[:3]
bar=frame(home,pady=8);mode=combo(bar,['Speech','Visual','Combined','Screen text','Files']);q=entry(bar)
rows=[];photos=[]
def find(event=None):
 global busy
 if busy:return
 busy=True;notice.set('Searching the local index…');s=q.get().strip();m=mode.get()
 def read():
  con=db()
  try:return combined(con,s) if m=='Combined' else ocr_search(con,s) if m=="Screen text" else search(con,s,m)
  finally:con.close()
 async_task(read,show)
def show(items):
 global busy,rows,photos
 busy=False;rows=items;tree.delete(*tree.get_children());photos=[]
 for i,(p,t,txt,jpg) in enumerate(items):
  pic=''
  if jpg:
   im=Image.open(io.BytesIO(jpg));im.thumbnail((104,59));pic=ImageTk.PhotoImage(im);photos.append(pic)
  tree.insert('','end',iid=str(i),text='',image=pic,values=(stamp(t),Path(p).name,txt[:140]))
 notice.set(f'{len(rows)} results shown   ·   Up to 60 matches. Double-click to play at the timestamp.')
 detail.set('No matches. Try a shorter word or a visual search.')
 if rows:tree.selection_set('0');select()
def selected():
 return rows[int(tree.selection()[0])] if tree.selection() else None
def select(*a):
 r=selected()
 if r:detail.set(r[0]+'\n'+r[2][:470])
def play():
 if r:=selected():subprocess.Popen(['ffplay',*(['-t',str(max(.1,props(c,r[0])[1]-max(0,float(r[1])-.5)))] if SAMPLE.exists() else []),'-hide_banner','-loglevel','error','-autoexit','-ss',str(max(0,float(r[1])-.5)),'-x','960','-y','540',str(allowed(r[0]))],creationflags=0x08000000)
def folder():
 if r:=selected():subprocess.Popen(['explorer.exe','/select,',str(allowed(r[0]))])
def export():
 path=fd.asksaveasfilename(defaultextension='.csv',initialfile='MediaDesk-transcripts.csv',filetypes=[('CSV','*.csv')])
 if path:
  with open(path,'w',encoding='utf-8-sig',newline='') as f:
   w=csv.writer(f);w.writerow(['Source','Start seconds','End seconds','Lithuanian transcript'])
   for p,a,b,t in c.execute('select path,at,until,txt from words join files on files.id=words.fid order by path,at'):w.writerow([p,a,b,"'"+t if t.startswith(('=','+','-','@')) else t])
  notice.set('Saved '+path)
btn(bar,'Search',find,True);btn(bar,'Export transcripts',export);q.bind('<Return>',find)
def example(m,s):
 mode.set(m);q.delete(0,'end');q.insert(0,s);find()
sug=frame(home,pady=4);label(sug,'Try',10,MUTED)
for m,s in [('Speech','šventė'),('Speech','miesto'),('Visual','people on a stage'),('Visual','restaurant')]:btn(sug,s,lambda m=m,s=s:example(m,s))
btn(sug,"Speech + scene",lambda:example("Combined","šventė | crowd"))
label(frame(home,pady=4),'Combined uses speech | visual description, e.g. šventė | crowd. Visual ranks English prompts. Review all machine suggestions.',10,MUTED)
detail=tk.StringVar()
bottom=tk.Frame(home,bg=BG);bottom.pack(side='bottom',fill='x')
actions=frame(bottom,pady=3);btn(actions,'▶  Play moment',play,True);btn(actions,'Show file',folder);btn(actions,'Inspect camera data',lambda:choose(selected()[0]) if selected() else None)
tk.Label(bottom,textvariable=detail,anchor='nw',bg=BG,fg=MUTED,justify='left',wraplength=1000,height=4).pack(fill='x',pady=3)
tree=table(home,[('TIME',95,False),('SOURCE',275,True),('MATCH',430,True)]);tree.bind('<<TreeviewSelect>>',select);tree.bind('<Double-1>',lambda e:play())
def refreshjobs():
 jobtree.delete(*jobtree.get_children())
 for p,s,m in c.execute('select path,state,message from queue order by case state when "Running" then 0 when "Error" then 1 else 2 end,rowid limit 500'):
  jobtree.insert('','end',text=s,values=(Path(p).name,m or p))
def add(paths):
 if SAMPLE.exists():notice.set('Sample mode keeps the archive queue locked.');return
 if not paths:return
 def runadd():
  con=db()
  try:return enqueue(con,paths)
  finally:con.close()
 def added(n):notice.set(str(n)+' files added. Press Start to index.');refreshjobs()
 async_task(runadd,added)
def start():
 if SAMPLE.exists():notice.set('Sample mode keeps indexing disabled.');return
 if not c.execute("select 1 from queue where state in ('Waiting','Running')").fetchone():notice.set('Add files to the queue first.');return
 lock=acquire()
 if not lock:notice.set('Indexing is already active.');return
 lock.close();STOP.unlink(missing_ok=True)
 with open(BASE/'worker.log','a') as log:subprocess.Popen([sys.executable,str(BASE/'worker.py'),device.get(),gap.get()],cwd=BASE,creationflags=0x08000000,stderr=log,stdout=log)
 notice.set('Indexing started. It can continue after the window closes.')
def pause():
 STOP.touch();notice.set('Pause requested. The current model call may take a moment.')
def clear():
 with c:c.execute("delete from queue where state!='Running'")
 refreshjobs();notice.set('Removed non-running jobs. Indexed data remains.')
def retry():
 with c:c.execute("update queue set state='Waiting' where state='Error'")
 refreshjobs()
label(frame(jobs,pady=7),'Build your local index',17)
label(frame(jobs),'Paprika LT v3 transcribes audio. CLIP samples frames. A: and K: are excluded. The index pauses below 8 GB free.',10,MUTED)
row=frame(jobs,pady=9);btn(row,'Add files',lambda:add(fd.askopenfilenames()));btn(row,'Add folder',lambda:add([p]) if (p:=fd.askdirectory()) else None);label(row,'Device');device=combo(row,['cpu','cuda'],6);label(row,'Frame interval (s)');gap=combo(row,['30','15','10','5','60','120'],5)
row=frame(jobs,pady=3);btn(row,'Start / resume',start,True);btn(row,'Pause',pause);btn(row,'Retry errors',retry);btn(row,'Clear waiting list',clear);btn(row,'Refresh',refreshjobs)
status=label(frame(jobs,pady=5),'',10,MINT)
jobtree=table(jobs,[('SOURCE',300,True),('LOCATION OR ERROR',470,True)]);jobtree.heading('#0',text='STATE')
label(frame(jobs),'Progress saves every two minutes. Closing the window leaves started jobs running. Pause before editing. First 500 jobs shown.',10,MUTED)
label(frame(copy,pady=8),'Make a verified H.265 copy',18)
label(frame(copy),'For supported Sony RTMD MP4 and Atomos MOV. Retains frame size and timing. Video becomes 10-bit 4:2:0.',11,MUTED)
src=tk.StringVar();dst=tk.StringVar();cam=tk.StringVar(value='Select one camera original to inspect its tracks.')
def choose(path):
 global busy
 if not path or busy:return
 if SAMPLE.exists() and Path(path).parent.suffix!='.mediadesk':notice.set('Use the two sample packages under Preserve camera data.');return
 page(2);busy=True;src.set(str(path));cam.set('Inspecting track layout…')
 def checkmedia():
  from preserve import inspect_source
  movie,info=inspect_source(allowed(path))
  return '\n'.join([f"{s['codec_type'].upper():8}     {s.get('codec_tag_string','')}    {s.get('codec_name','')}    {s.get('nb_frames','?')} samples    {s.get('tags',{}).get('timecode','')}" for s in info['streams']])+'\n\n'+('Sony timed metadata found. Gyro samples are checked during the copy.' if any(t.desc==b'rtmd' for t in movie.tracks) else 'Atomos recorder. No Sony gyro track detected.')
 def inspected(t):
  global busy
  busy=False;cam.set(t)
 async_task(checkmedia,inspected)
for title,var,fn in [('Choose source',src,lambda:choose(fd.askopenfilename())),('Output folder',dst,lambda:dst.set(fd.askdirectory() or dst.get()))]:
 row=frame(copy,pady=9);btn(row,title,fn);label(row,textvariable=var,col=MUTED)
tk.Label(copy,bg=PANEL,fg=INK,anchor='nw',padx=18,pady=15,height=6,textvariable=cam,justify='left',font=('Consolas',11)).pack(fill='x',pady=10)
row=frame(copy,pady=6);label(row,'CRF');crf=combo(row,['20','18','16','22','24'],5);label(row,'Preset');preset=combo(row,['medium','fast','slow']);label(row,'Lower CRF retains more detail. Slower presets take longer.',10,MUTED)
def create():
 if SAMPLE.exists():notice.set('Sample mode leaves all camera originals untouched. Use Archive to verify sample copies.');return
 global copying,busy
 if copying or busy or not src.get() or not dst.get():notice.set('Choose a source and output folder, then wait for inspection.');return
 from preserve import encode
 if not msg.askyesno('Check output space',check_space(allowed(dst.get()),allowed(src.get()))+'\nEstimate only. A second temporary video is required. Continue?'):return
 args=(src.get(),dst.get(),int(crf.get()),preset.get());(BASE/'cancel-copy').unlink(missing_ok=True)
 copying=busy=True
 def done(p):
  global copying,busy
  copying=busy=False;notice.set('Verified copy saved. Keep the original.');os.startfile(p)
 async_task(lambda:encode(*args,notify=lambda x:events.put((notice.set,x))),done)
row=frame(copy,pady=8);btn(row,'Create verified copy',create,True);btn(row,'Cancel copy',lambda:(BASE/'cancel-copy').touch())
tk.Label(copy,bg=BG,fg=MUTED,wraplength=850,justify='left',anchor='w',text='Copies original audio, timecode and supported timed metadata. A verification report and matching sidecars go into a new folder. Use a drive with room for both the temporary video and the finished copy. Original camera descriptors describe acquisition. Test playback, color, stabilization and relinking in your editor. Keep the camera originals.').pack(fill='x',pady=9)
def tick():
 try:
  f,secs=c.execute('select count(*),sum(done) from files').fetchone();w=c.execute('select count(*) from words').fetchone()[0];n=c.execute('select count(*) from frames').fetchone()[0]
  stats.config(text=f'{f} sources     /     {stamp(secs or 0)} indexed     /     {w} segments     /     {n} frames')
  s=(BASE/'status.txt');summary='   '.join(f'{a} {b}' for a,b in c.execute('select state,count(*) from queue group by state'))
  status.config(text=(summary+'   ·   '+(s.read_text(encoding='utf8') if s.exists() else 'Ready'))[:130] if summary else 'Empty queue   ·   No jobs scheduled')
  if jobs.winfo_ismapped():refreshjobs()
 finally:root.after(4000,tick)
def close():
 if copying:msg.showinfo('Copy running','Cancel the copy or let verification finish before closing.');return
 c.close();root.destroy()
root.protocol('WM_DELETE_WINDOW',close);root.report_callback_exception=lambda t,v,b:msg.showerror('MediaDesk',str(v))
redraw=panels.install(globals())
def lock_buttons(parent,names):
 for el in parent.winfo_children():
  if isinstance(el,tk.Button) and el.cget('text') in names:el.config(state='disabled')
  lock_buttons(el,names)
if SAMPLE.exists():
 lock_buttons(root,{'Start / resume','Pause','Retry errors','Clear waiting list','Add files','Add folder','Choose source','Output folder','Create verified copy','Cancel copy','Inspect camera data'})
 cam.set('Sample mode   /   No archive writes or new transcodes.\nUse the buttons below to inspect previous test encodes.')
 demo=frame(copy,pady=4)
 for f in BASE.parent.glob('*.mediadesk/*'):
  if f.suffix.lower() in ('.mp4','.mov'):btn(demo,'Inspect '+f.name,lambda p=f:choose(p))
 def enable():
  if msg.askyesno('Leave sample mode?', 'Enable choosing real media for future jobs? This does not start a scan. Reopen MediaDesk to apply.'):
   SAMPLE.unlink(missing_ok=True);notice.set('Reopen MediaDesk to enable full controls.')
 btn(frame(jobs,pady=3),'Enable archive controls on next launch',enable)
page(0);poll();tick();refreshjobs();find()
if '--test' in sys.argv:
 def checkgui():
  assert len(pages)==6;[page(i) for i in (1,2,3,4,5,0)];print('GUI ready',len(rows));close()
 root.report_callback_exception=lambda t,v,b:print('ERROR',t,v);root.withdraw();root.after(1800,checkgui);root.after(5000,close)
root.mainloop()
