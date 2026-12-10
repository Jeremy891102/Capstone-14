import unittest
from run_model import validate
class Validation(unittest.TestCase):
 def result(self,value,reason='stop'):
  return {'choices':[{'finish_reason':reason,'message':{'content':value}}]}
 def test_valid_and_not_visible(self):
  self.assertEqual(validate(self.result('{"s_correct":false,"s_error_types":["A","E"]}'),['s_correct','s_error_types']),[])
  self.assertEqual(validate(self.result('{"s_correct":"not_visible"}'),['s_correct']),[])
 def test_reject_wrong_types_and_keys(self):
  for value in ['{"s_correct":1}', '{"s_correct":true,"extra":false}', '{"s_correct":NaN}', '{"s_correct":null}']:
   self.assertTrue(validate(self.result(value),['s_correct']))
  for value in ['["F"]','["A","A"]','[null]','[["A"]]']:
   self.assertTrue(validate(self.result('{"s_error_types":'+value+'}'),['s_error_types']))
 def test_truncation_thinking_and_invalid_json(self):
  self.assertTrue(validate(self.result('{"s_correct":true}','length'),['s_correct']))
  self.assertTrue(validate(self.result('<think>x</think>{"s_correct":true}'),['s_correct']))
if __name__=='__main__':unittest.main()
