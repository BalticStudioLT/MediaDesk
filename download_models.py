from pathlib import Path
import requests,hashlib,concurrent.futures as cf
def fetch(spec):
 name,id,rev,names=spec
 base='https://huggingface.co/'
 meta=requests.get(base+'api/models/'+id+'/revision/'+rev+'?blobs=true',timeout=30).json()
 assert meta['sha']==rev
 for a in meta['siblings']:
  s=a['rfilename']
  if s not in names.split():continue
  p=Path(__file__).resolve().parent/'models'/name/s
  p.parent.mkdir(parents=True,exist_ok=True)
  if p.exists() and p.stat().st_size==a['size']:
   if 'lfs' not in a:continue
   with p.open('rb') as src:
    if hashlib.file_digest(src,'sha256').hexdigest()==a['lfs']['sha256']:continue
  tmp=p.with_suffix('.partial')
  with requests.get(base+id+'/resolve/'+rev+'/'+s,stream=True,timeout=90) as r:
   if not r.ok:raise ValueError(r.status_code,s)
   h=hashlib.sha256()
   with tmp.open('wb') as f:
    for b in r.iter_content(2**20):f.write(b);h.update(b)
  assert tmp.stat().st_size==a['size']
  if 'lfs' in a:assert h.hexdigest()==a['lfs']['sha256']
  tmp.replace(p);print(p,flush=True)
if __name__=='__main__':
 with cf.ThreadPoolExecutor(2) as pool:list(pool.map(fetch,[('lt','RobertasTa/paprika-whisper-lt-v3-ct2-int8','14900659e3e4c3634bd1b8ee0585eb18ce5d9b58','README.md config.json model.bin tokenizer.json preprocessor_config.json vocabulary.json'),('clip','Xenova/clip-vit-base-patch32','6b7c523703ae26e39be4b03774966f8571c7f523','README.md config.json onnx/vision_model_quantized.onnx onnx/text_model_quantized.onnx tokenizer.json preprocessor_config.json')]))
