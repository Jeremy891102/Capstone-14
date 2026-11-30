import os
os.environ.update(CUDA_VISIBLE_DEVICES='',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1')
import sys,json,pathlib,torch,re,importlib.metadata
from transformers import AutoProcessor,AutoConfig
from transformers.video_utils import VideoMetadata
name=sys.argv[1];root=pathlib.Path('/home/nyu-data/open_model_gates_20261125');out=root/'reliability_audit_20261129';path=pathlib.Path('/home/nyu-data/models')/('Qwen3.5-122B-A10B-GPTQ-Int4' if name=='122B' else 'Qwen3-VL-32B-Instruct');p=AutoProcessor.from_pretrained(path,local_files_only=True);cfg=AutoConfig.from_pretrained(path,local_files_only=True);torch.set_num_threads(1);results=[]
for item in json.loads((root/'qwen35_gate3_resume_20261129/prepared_workload.json').read_text()):
 q=item['request']
 if q['call_id']!='cc4d-28_42::batch=1':continue
 m=item['media'];n=m['frames'];h=m['height'];w=m['width'];meta=VideoMetadata(total_num_frames=n,fps=2,width=w,height=h,duration=n/2,video_backend='opencv',frames_indices=list(range(n)))
 msg=[{'role':'system','content':q['system']},{'role':'user','content':[{'type':'video'},{'type':'text','text':q['user']}]}];kw={'enable_thinking':False} if name=='122B' else {};text=p.apply_chat_template(msg,tokenize=False,add_generation_prompt=True,**kw)
 enc=p(text=[text],videos=[torch.empty((n,3,h,w),dtype=torch.uint8,device='meta')],video_metadata=[meta],do_sample_frames=False,do_resize=True,cap_pixels_per_frame=False,size={'longest_edge':600000000,'shortest_edge':4096},input_data_format='channels_first',return_tensors='pt');ids=enc['input_ids'][0];render=p.tokenizer.decode(ids,skip_special_tokens=False);collapsed=re.sub(r'(?:<\|video_pad\|>)+',lambda m:f'[VIDEO_TOKENS x {m.group().count("<|video_pad|>")}]',render);(out/f'{name}_{item["run"]}_processor.txt').write_text(collapsed);(out/f'{name}_{item["run"]}_template.txt').write_text(text)
 results.append({'run':item['run'],'input_tokens':len(ids),'video_tokens':int((ids==cfg.video_token_id).sum()),'grid_thw':enc['video_grid_thw'].tolist(),'transformers':importlib.metadata.version('transformers'),'template_kwargs':kw})
(out/f'{name}_selected_render.json').write_text(json.dumps(results,indent=2));print(results)
