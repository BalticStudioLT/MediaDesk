"""MediaDesk feature panels. Called with the main window's UI helpers."""
from studio import *
import tkinter as tk
from tkinter import filedialog as fd,messagebox as msg
from PIL import ImageTk
def install(context):
 globals().update({k:v for k,v in context.items() if not k.startswith('__')})
 def go_async(fn,finish):
  if context['busy']:return
  context['busy']=True;notice.set('Working locally…')
  def done(v):
   context['busy']=False;finish(v)
  def task():
   con=db()
   try:return fn(con)
   finally:con.close()
  async_task(task,done)
 def runocr():
  go_async(scan_text,notice.set)
 def picture_search():
  f=fd.askopenfilename(title='Find scenes resembling a reference frame',filetypes=[('Images','*.png *.jpg *.jpeg *.webp *.bmp')])
  if f:go_async(lambda d:match_picture(d,allowed(f).read_bytes()),show)
 def similar():
  if r:=selected():go_async(lambda d:same_scene(d,r[0],r[1]),show)
 def captions():
  if r:=selected():
   dest=fd.askdirectory(title='New transcript package')
   if dest:notice.set('Saved '+str(export_text(c,r[0],allowed(dest))))
 def pin():
  if r:=selected():
   p,t,txt,_=r;end=props(c,p)[1]
   hit=c.execute('select until from words join files on fid=files.id where path=? and at=? and instr(?,txt)=1',(p,t,txt)).fetchone()
   a=t if hit else max(0,t-2);b=min(end,hit[0] if hit else t+6)
   if b<=a:raise ValueError('No indexed duration')
   with c:c.execute('insert into shots(path,at,until,note) values(?,?,?,?)',(p,a,b,txt))
   redraw();notice.set('Added to Selects   ·   '+stamp(a)+' to '+stamp(b))
 btn(actions,'Similar frames',similar);btn(actions,'+ Select',pin,True);btn(actions,'Subtitles + JSON',captions)
 btn(sug,'Search by image',picture_search);tools=frame(jobs,pady=4);btn(tools,'Read screen text',runocr);btn(tools,'Tag frames',lambda:go_async(tag_library,notice.set));label(tools,'Uses cached thumbnails only',10,MUTED)
 sel,dups,archive=pages[3:]
 label(frame(sel,pady=4),'Selects   /   Resolve timeline',17)
 label(frame(sel),'Select a row to adjust in and out points in seconds. Markers use the clip note. Export links back to the original files.',10,MUTED)
 controls=frame(sel,pady=8)
 def current():return int(shots.selection()[0]) if shots.selection() else None
 def sheet():return c.execute('select path,at,until,note from shots order by id').fetchall()
 def render():
  out=fd.asksaveasfilename(defaultextension='.fcpxml',initialfile='MediaDesk-selects.fcpxml',filetypes=[('Final Cut XML','*.fcpxml')])
  if out:timeline(c,allowed(out),sheet());notice.set('Saved '+out+'   ·   Import as a timeline in Resolve.')
 def drop():
  with c:c.execute('delete from shots where id=?',(current(),))
  redraw()
 def move(dir):
  key=current()
  if key is None:return
  keys=list(map(int,shots.get_children()));i=keys.index(key)+dir
  if not 0<=i<len(keys):return
  target=keys[i]
  with c:
   for a,b in [(key,-1),(target,key),(-1,target)]:c.execute('update shots set id=? where id=?',(b,a))
  redraw(target)
 btn(controls,'Export FCPXML',render,True);btn(controls,'Move up',lambda:move(-1));btn(controls,'Move down',lambda:move(1));btn(controls,'Remove from list',drop)
 length=label(controls,'',10,MINT)
 edit=frame(sel,pady=6);label(edit,'In');a=tk.Entry(edit,width=9);a.pack(side='left');label(edit,'Out');b=tk.Entry(edit,width=9);b.pack(side='left');label(edit,'Note');note=entry(edit)
 def change():
  key=current()
  if key is None:return
  p=c.execute('select path from shots where id=?',(key,)).fetchone()[0]
  start,end=float(a.get()),float(b.get())
  if not 0<=start<end<=props(c,p)[1]+.0001:raise ValueError('Use the indexed time range of this clip.')
  with c:c.execute('update shots set at=?,until=?,note=? where id=?',(start,end,note.get(),key))
  redraw(key)
 btn(edit,'Update',change)
 shots=table(sel,[('FILE',260,True),('IN / OUT',155,False),('NOTE',395,True)])
 pics=[]
 def sync(event=None):
  if key:=current():
   r=c.execute('select at,until,note from shots where id=?',(key,)).fetchone()
   if r:
    for w,val in zip((a,b,note),r):w.delete(0,'end');w.insert(0,str(val))
 shots.bind('<<TreeviewSelect>>',sync)
 def redraw(key=None):
  pics.clear();shots.delete(*shots.get_children());sec=0
  for i,p,t,u,s in c.execute('select id,path,at,until,note from shots order by id'):
   img=c.execute('select thumb from frames join files on files.id=fid where path=? order by abs(at-?) limit 1',(p,t)).fetchone()
   sec+=u-t;pic=''
   if img:
    im=Image.open(io.BytesIO(img[0]));im.thumbnail((104,59));pic=ImageTk.PhotoImage(im);pics.append(pic)
   shots.insert('','end',iid=str(i),text='',image=pic,values=(Path(p).name,f'{t:.2f} – {u:.2f}',s[:100]))
  length.config(text=f'{len(shots.get_children())} clips   ·   {sec:.1f} s')
  if shots.get_children():shots.selection_set(str(key) if key else shots.get_children()[0]);sync()
 redraw()
 label(frame(dups,pady=3),'Duplicate review',17)
 label(frame(dups),'Five sampled frames per clip. Similarity ignores audio, captions and camera metadata. Only SHA-256 confirms identical file bytes.',10,MUTED)
 drow=frame(dups,pady=6)
 def rescan():
  paths=previews() if SAMPLE.exists() else fd.askopenfilenames(title='Choose videos to compare')
  if len(paths)<2:notice.set("Select two or more clips or configure sample-previews.json.")
  if len(paths)>1:go_async(lambda con:compare(con,paths),lambda n:drawpairs())
 def mark(value):
  if not pairs.selection():return
  key=int(pairs.selection()[0]);x,y=results[key][:2]
  with c:c.execute('insert or replace into reviewed values(?,?)',(json.dumps([x,y]),value))
  drawpairs(key)
 btn(drow,'Compare previews' if SAMPLE.exists() else 'Choose videos',rescan,True)
 btn(drow,'Keep both',lambda:mark('Keep both'));btn(drow,'Review later',lambda:mark('Review later'))
 count=label(drow,'',10,MINT)
 side=frame(dups,pady=4)
 left=label(side);right=label(side)
 pairs=table(dups,[('CLIP A',218,True),('CLIP B',218,True),('CHECK',172,False),('DECISION',140,False)]);pairs.heading('#0',text='SIMILARITY')
 results=[]
 def showpair(event=None):
  if not pairs.selection():return
  row=results[int(pairs.selection()[0])]
  for l,p in zip([left,right],row[:2]):
   n,img=c.execute('select n,thumb from fingerprint where path=?',(p,)).fetchone()
   pic=ImageTk.PhotoImage(Image.open(io.BytesIO(img)))
   l.config(image=pic,text=f'   {Path(p).name[:27]}\n   {n/1e6:.2f} MB',compound='left');l.pic=pic
  notice.set('A   '+row[0]+'\nB   '+row[1])
 def drawpairs(key=0):
  pairs.delete(*pairs.get_children());results.clear()
  results.extend(c.execute('select a,b,score,exact from found order by exact desc,score desc'))
  for i,(x,y,score,exact) in enumerate(results):
   pick=c.execute('select decision from reviewed where path=?',(json.dumps([x,y]),)).fetchone()
   pairs.insert('','end',iid=str(i),text=f'{score:.2f}%',values=(Path(x).name,Path(y).name,'SHA-256 identical' if exact else 'Visual only',pick[0] if pick else 'Undecided'))
  count.config(text=f'{len(results)} pairs   ·   {sum(r[3] for r in results)} exact')
  if results:pairs.selection_set(str(key))
  else:
   for l in [left,right]:l.config(image='',text='')
 pairs.bind('<<TreeviewSelect>>',showpair);drawpairs()
 label(frame(archive,pady=6),'Retention & verification',17)
 label(frame(archive),'Use delivery dates from your agreements. Dates are reminders only. No files are automatically moved, compressed or deleted.',10,MUTED)
 area=frame(archive,pady=7);label(area,'Delivery date');datebox=tk.Entry(area,width=14);datebox.pack(side='left');datebox.insert(0,'YYYY-MM-DD')
 policy=combo(area,['Keep','6 months','12 months'],12)
 def sethold():
  if not atable.selection():return
  p=atable.selection()[0];m=[0,6,12][policy.current()];d=datebox.get() if m else ''
  review_date(d,m)
  with c:c.execute('insert or replace into holds values(?,?,?)',(p,d,m))
  reload_hold()
 btn(area,'Save policy',sethold,True)
 def verify():
  paths=[p for p in BASE.parent.glob('*.mediadesk/*') if p.suffix.lower() in ['.mov','.mp4']] if SAMPLE.exists() else fd.askopenfilenames(title='Choose media in verified packages')
  if paths:go_async(lambda d:'\n'.join(inspect_package(p) for p in paths),lambda s:msg.showinfo('Package verification',s))
 btn(area,'Verify sample copies' if SAMPLE.exists() else 'Verify packages',verify)
 label(frame(archive,pady=4),'Index disk   ·   '+disk_space.format_disk_line(disk_space.get_disk_space(BASE)),10,MINT)
 atable=table(archive,[('SOURCE',275,True),('DELIVERED',122,False),('POLICY',130,False),('REVIEW',128,False)]);atable.heading('#0',text='SOURCE GB')
 def reload_hold():
  atable.delete(*atable.get_children())
  for p,n,d,m in c.execute('select files.path,bytes,delivery,months from files left join holds on files.path=holds.path order by bytes desc'):
   atable.insert('','end',iid=p,text=f'{n/1e9:.2f}',values=(Path(p).name,d or '—',str(m)+' months' if m else 'Keep',review_date(d,m)))
 def update_hold(*args):
  if atable.selection():
   p=atable.selection()[0];notice.set(p)
   values=c.execute('select delivery,months from holds where path=?',(p,)).fetchone() or ('',0)
   datebox.delete(0,'end');datebox.insert(0,values[0] or 'YYYY-MM-DD');policy.current([0,6,12].index(values[1]))
 atable.bind('<<TreeviewSelect>>',update_hold);reload_hold()
 archive.bind('<Map>',lambda e:reload_hold() if e.widget==archive else None)
 return redraw

