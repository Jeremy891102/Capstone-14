"""CPU-only postprocessor for this one authorized Gate3 run."""
import os
os.environ.update(CUDA_VISIBLE_DEVICES='',PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
import pathlib,time,json,subprocess,sys
root=pathlib.Path('/home/nyu-data/open_model_gates_20261125');out=root/'qwen35_gate3_resume_20261129'
while not (out/'summary.json').exists():time.sleep(30)
summary=json.loads((out/'summary.json').read_text())
if summary['status']!='completed':print('Gate3 failed; no complete evaluation',flush=True);sys.exit(1)
assert summary['calls']==516
subprocess.run([sys.executable,str(root/'score_gate3.py'),'--evidence',str(out)],check=True)
print('CPU scoring complete',flush=True)
