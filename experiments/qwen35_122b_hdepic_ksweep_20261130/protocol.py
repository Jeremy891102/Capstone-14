"""Frozen text conversion and strict answer accounting. No answer repair/retry."""
import json

def messages(row, video_url):
 body=row['body']
 system=body['systemInstruction']['parts']
 assert len(system)==1 and set(system[0])=={'text'}
 parts=body['contents'][0]['parts']
 assert all(set(p)=={'text'} for p in parts)
 content=[{'type':'text','text':p['text']} for p in parts]
 if video_url:content.insert(0,{'type':'video_url','video_url':{'url':video_url}})
 return [{'role':'system','content':system[0]['text']},{'role':'user','content':content}]

def parse_answer(text, ids):
 def pairs(items):
  result={}
  for k,v in items:
   if k in result:raise ValueError('duplicate key')
   result[k]=v
  return result
 def bad_constant(x):raise ValueError(x)
 result={'predictions':{},'format_error':False,'not_visible':0,'abstentions':0}
 try:
  obj=json.loads(text,object_pairs_hook=pairs,parse_constant=bad_constant)
  if not isinstance(obj,dict) or set(obj)!=set(ids):raise ValueError('keys mismatch')
  result['predictions']=obj
  for value in obj.values():
   if value=='not_visible':result['not_visible']+=1
   elif value in [None,'','abstain','unknown','cannot_answer']:result['abstentions']+=1
   elif not isinstance(value,str) or value not in list('ABCDE'):result['format_error']=True
 except (ValueError,TypeError):result['format_error']=True
 return result
