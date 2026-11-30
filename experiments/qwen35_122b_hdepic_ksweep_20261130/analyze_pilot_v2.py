"""Measured runtime extrapolation, preserving pilot calls for official reuse."""
import json,pathlib,statistics,re
ROOT=pathlib.Path(__file__).resolve().parent

def counters(path):
 result={}
 for line in path.read_text().splitlines():
  if line.startswith('#'):continue
  if any(x in line for x in ['prefix_cache_hits_total','prefix_cache_queries_total','mm_cache_hits_total','mm_cache_queries_total']):
   name=line.split('{')[0].split()[0]
   result[name]=result.get(name,0)+float(line.split()[-1])
 return result

def main():
 pre=json.loads((ROOT/'preflight.json').read_text());summary=json.loads((ROOT/'pilot/summary.json').read_text());assert summary['status']=='completed'
 rs=summary['records'];assert len(rs)==37 and not any(r['format_error'] for r in rs)
 callrows=[]
 for p in sorted((ROOT/'pilot/calls').glob('k*/*/record.json')):
  r=json.loads(p.read_text());before=counters(p.parent/'metrics_before.txt');after=counters(p.parent/'metrics_after.txt')
  callrows.append({**r,'cache_counter_delta':{k:v-before.get(k,0) for k,v in after.items()}})
 cold=rs[0]['latency_s'];warm=statistics.mean(r['latency_s'] for r in rs[1:]);ratio=pre['mean_frames']/pre['pilot_frames']
 # Each k traverses 73 clips; estimate one cold call per video per k.
 # Within each k, remaining same-video calls use measured warm means.
 warm_by_k={k:statistics.mean(r['latency_s'] for r in rs if r['k']==k and r['index']!=1) for k in [1,8,32]}
 warm_by_k[4]=warm_by_k[1]+(warm_by_k[8]-warm_by_k[1])*3/7
 warm_by_k[16]=warm_by_k[8]+(warm_by_k[32]-warm_by_k[8])/3
 prefill_overhead=max(0,cold-warm_by_k[1])
 estimates={}
 for k,n in [(1,2336),(4,584),(8,292),(16,146),(32,73)]:
  estimates[k]=(73*prefill_overhead+n*warm_by_k[k])*ratio
 point=sum(estimates.values());conservative=point*1.5
 cache_queries=sum(v for r in callrows for k,v in r['cache_counter_delta'].items() if 'prefix_cache_queries' in k);cache_hits=sum(v for r in callrows for k,v in r['cache_counter_delta'].items() if 'prefix_cache_hits' in k)
 result=dict(pilot_video=pre['pilot_video'],calls=callrows,cold_s=cold,warm_mean_s=warm,speedup=cold/warm,prefix_cache_queries=cache_queries,prefix_cache_hits=cache_hits,prefix_hit_fraction=cache_hits/cache_queries if cache_queries else None,warm_seconds_by_k=warm_by_k,prefill_overhead_s=prefill_overhead,video_estimate_seconds_by_k=estimates,video_wall_hours=point/3600,video_gpu_hours=4*point/3600,conservative_video_wall_hours=conservative/3600,decision='proceed' if max(point,conservative)<=48*3600 else 'stop_over_48h',method='Five passes ×73 video-prefill overhead (cold k1 minus mean warm k1), plus all calls at measured warm k1/8/32 times; k4/16 linearly interpolated. Frame-scaled by population mean/pilot; all latency scaled conservatively, including decode. Conservative scenario=1.5×point, not a confidence interval. GPU hours=wall time×4 A100. Startup and CPU preparation excluded; point estimate before subtracting 37 reused pilot calls.')
 (ROOT/'pilot_estimate_v2.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='calls'},indent=2))
if __name__=='__main__':main()
