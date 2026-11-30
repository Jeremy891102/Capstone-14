import os
os.environ.update(CUDA_VISIBLE_DEVICES='',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1')
import pathlib,json,sys,hashlib,subprocess
sys.path.insert(0,'/home/nyu-data/argon_oracle_20261125/src')
from video_report.prompting import PromptTemplates,render
from video_report.benchmarks.schema import FieldSpec
import imageio_ffmpeg,cv2
p=pathlib.Path('/home/nyu-data/open_model_gates_20261125/reliability_audit_20261129');src=pathlib.Path('/home/nyu-data/argon_oracle_20261125');sample=json.loads((p/'F_selection.json').read_text())['sample'];clips=p/'F_clips';clips.mkdir(exist_ok=True);work=[]
t=PromptTemplates(system=(src/'experiments/cc4d_oracle_argon/prompts/system.txt').read_text(),user=(src/'experiments/cc4d_oracle_argon/prompts/user.txt').read_text())
for x in sample:
 r=x['report'];system,user=render(t,[FieldSpec.model_validate(f) for f in r['fields']],r['input']['context'],['task_name','step','error_definitions']);v=r['input']['videos'][0];tr=v['time_range'];video=pathlib.Path('/home/nyu-data/datasets/captaincook4d/gopro_360p')/v['uri'];assert video.exists(),video;clip=clips/(r['id']+'.mp4');assert not clip.exists(),'Refuse overwrite'
 # Identical Argon LocalMedia.clip ffmpeg flags and height480/fps2; new persistent folder, no cleanup.
 cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-ss',str(tr['start']),'-t',str(tr['end']-tr['start']),'-i',str(video),'-vf','scale=-2:480','-r','2.0','-an','-c:v','libx264','-crf','30','-preset','veryfast',str(clip)];subprocess.run(cmd,check=True,timeout=600)
 cap=cv2.VideoCapture(str(clip));n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT));h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT));w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));cap.release();assert n>0
 q={'call_id':r['id'],'report_id':r['id'],'field_ids':[f['id'] for f in r['fields']],'system':system,'user':user,'generation':{'temperature':0.0,'max_output_tokens':8192,'response_format':'json'}};work.append({'request':q,'media':{'path':str(clip),'frames':n,'height':h,'width':w,'sha256':hashlib.sha256(clip.read_bytes()).hexdigest(),'source':str(video),'time_range':tr},'stratum':x['stratum'],'truth':x['truth'],'ffmpeg_argv':cmd})
(p/'F_workload.json').write_text(json.dumps(work,indent=2));print('Prepared',len(work),'F clips and exact Argon prompts',flush=True)
