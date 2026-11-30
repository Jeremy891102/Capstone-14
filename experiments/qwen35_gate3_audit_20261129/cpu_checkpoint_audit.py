import os
os.environ.update(CUDA_VISIBLE_DEVICES='',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1')
import json, pathlib,struct,collections,difflib,torch,re
from transformers import AutoProcessor,AutoConfig
from transformers.video_utils import VideoMetadata
root=pathlib.Path('/home/nyu-data/open_model_gates_20261125');out=root/'reliability_audit_20261129';out.mkdir(exist_ok=True)
torch.set_num_threads(1)
models={'122B':pathlib.Path('/home/nyu-data/models/Qwen3.5-122B-A10B-GPTQ-Int4'),'32B':pathlib.Path('/home/nyu-data/models/Qwen3-VL-32B-Instruct')}
summary={}
for name,path in models.items():
 p=AutoProcessor.from_pretrained(path,local_files_only=True);cfg=AutoConfig.from_pretrained(path,local_files_only=True);summary[name]={}
 for run in ['k32_fwd_k8','k32_fwd_kall']:
  qs=[json.loads(l) for l in (root/'qwen35_gate3_resume_20261129'/run/'snapshot/requests.jsonl').read_text().splitlines()];q=next(q for q in qs if q['call_id']=='cc4d-28_42::batch=1')
  msg=[{'role':'system','content':q['system']},{'role':'user','content':[{'type':'video'},{'type':'text','text':q['user']}]}]
  kw={'enable_thinking':False} if name=='122B' else {}
  text=p.apply_chat_template(msg,tokenize=False,add_generation_prompt=True,**kw);(out/f'{name}_{run}_template.txt').write_text(text)
  summary[name][run]={'call_id':q['call_id'],'generation':q['generation'],'template_kwargs':kw,'template_suffix':text[-100:],'system':q['system']}
 if name=='122B':
  grids=[]
  for c in json.loads((root/'cases.json').read_text()):
   n=c['frames'];h=c['clip_height'];w=c['clip_width'];meta=VideoMetadata(total_num_frames=n,fps=2,width=w,height=h,duration=n/2,video_backend='opencv',frames_indices=list(range(n)))
   q=c['request'];msg=[{'role':'system','content':q['system']},{'role':'user','content':[{'type':'video'},{'type':'text','text':q['user']}]}];text=p.apply_chat_template(msg,tokenize=False,add_generation_prompt=True,enable_thinking=False)
   enc=p(text=[text],videos=[torch.empty((n,3,h,w),dtype=torch.uint8,device='meta')],video_metadata=[meta],do_sample_frames=False,do_resize=c['do_resize'],cap_pixels_per_frame=False,size={'longest_edge':600000000,'shortest_edge':4096},input_data_format='channels_first',return_tensors='pt');ids=enc['input_ids'][0];render=p.tokenizer.decode(ids,skip_special_tokens=False)
   collapsed=re.sub(r'(?:<\|video_pad\|>)+',lambda m:f'[VIDEO_TOKENS x {m.group().count("<|video_pad|>")}]',render)
   (out/f'122B_case_{c["case"].replace("/","_")}_processor.txt').write_text(collapsed)
   grids.append({'case':c['case'],'frames':n,'grid_thw':enc['video_grid_thw'].tolist(),'video_tokens':int((ids==cfg.video_token_id).sum()),'input_tokens':len(ids),'timestamp_samples':re.findall(r'<[^>]*>|\d\d:\d\d:\d\d[^< ]*',collapsed[:1500])})
  summary[name]['grids']=grids
  headers={};examples={}
  for f in sorted(path.glob('*.safetensors')):
   with f.open('rb') as h:sz=struct.unpack('<Q',h.read(8))[0];head=json.loads(h.read(sz))
   for k,v in head.items():
    if k=='__metadata__':continue
    group='vision_merger' if 'visual' in k and ('merger' in k or 'projector' in k) else 'vision_encoder' if 'visual' in k else 'lm_head' if 'lm_head' in k else 'experts' if '.experts.' in k else 'shared_expert' if 'shared_expert' in k else 'attention' if 'attn' in k else 'other'
    key=f'{group}:{v["dtype"]}:{k.split(".")[-1]}';headers[key]=headers.get(key,0)+1;examples.setdefault(key,[])
    if len(examples[key])<3:examples[key].append(k)
  summary[name]['tensor_header_counts']=headers;summary[name]['tensor_header_examples']=examples;summary[name]['quantization_config']=json.loads((path/'config.json').read_text())['quantization_config']
for run in ['k32_fwd_k8','k32_fwd_kall']:
 a=(out/f'32B_{run}_template.txt').read_text();b=(out/f'122B_{run}_template.txt').read_text();(out/f'{run}_template.diff').write_text(''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='32B',tofile='122B')))
(out/'cpu_checkpoint_audit.json').write_text(json.dumps(summary,indent=2));print('CPU checkpoint audit complete')
