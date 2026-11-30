import unittest
from protocol import messages, parse_answer
class ProtocolTest(unittest.TestCase):
 def test_media_only_difference(self):
  r={'field_ids':['x'],'body':{'systemInstruction':{'parts':[{'text':'sys'}]},'contents':[{'role':'user','parts':[{'text':'Video head_cam; this clip starts at 0 seconds.'},{'text':'question\nA. foo'}]}]}}
  a=messages(r,'data:video/mp4;base64,eA==');b=messages(r,None)
  self.assertEqual(a[0],b[0]);self.assertEqual(a[1]['content'][1:],b[1]['content']);self.assertEqual(len(a[1]['content']),3)
 def test_invalid_not_silently_repaired(self):
  for text in ['{"x":"A","x":"B"}','{"x":NaN}','```json\n{"x":"A"}\n```','{"x":"A","z":"B"}']:
   self.assertTrue(parse_answer(text,['x'])['format_error'])
  self.assertEqual(parse_answer('{"x":"not_visible"}',['x'])['not_visible'],1)
  self.assertFalse(parse_answer('{"x":"C"}',['x'])['format_error'])
if __name__=='__main__':unittest.main()
