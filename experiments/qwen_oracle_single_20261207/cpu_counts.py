import os
os.environ.update(CUDA_VISIBLE_DEVICES='',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1')
import sys,json,pathlib,torch
from transformers import AutoProcessor,AutoConfig
from transformers.video_utils import VideoMetadata
name=sys.argv[1];root=pathlib.Path('/home/nyu-data/qwen_oracle_single_20261207');path=pathlib.Path('/home/nyu-data/models')/('Qwen3.5-122B-A10B-GPTQ-Int4' if name=='122B' else 'Qwen3-VL-32B-Instruct');p=AutoProcessor.from_pretrained(path,local_files_only=True);cfg=AutoConfig.from_pretrained(path,local_files_only=True);torch.set_num_threads(1);out=[]
for index,x in enumerate(json.loads((root/'workload.json').read_text())):
 q=x['request'];m=x['media'];n=m['frames'];h=m['height'];w=m['width'];meta=VideoMetadata(total_num_frames=n,fps=2,width=w,height=h,duration=n/2,video_backend='opencv',frames_indices=list(range(n)));msg=[{'role':'system','content':q['system']},{'role':'user','content':[{'type':'video'},{'type':'text','text':q['user']}]}];kw={'enable_thinking':False} if name=='122B' else {};txt=p.apply_chat_template(msg,tokenize=False,add_generation_prompt=True,**kw);enc=p(text=[txt],videos=[torch.empty((n,3,h,w),dtype=torch.uint8,device='meta')],video_metadata=[meta],do_sample_frames=False,do_resize=True,cap_pixels_per_frame=False,size={'longest_edge':600000000,'shortest_edge':4096},input_data_format='channels_first',return_tensors='pt');ids=enc['input_ids'][0];out.append({'call_id':q['call_id'],'input_tokens':len(ids),'video_tokens':int((ids==cfg.video_token_id).sum()),'frames':n,'grid_thw':enc['video_grid_thw'].tolist()});assert len(ids)+8192<=262144
 if (index+1)%100==0:print(name,'counted',index+1,flush=True)
(root/f'{name}_cpu_counts.json').write_text(json.dumps(out,indent=2));print(name,len(out),'max input',max(x['input_tokens'] for x in out))
