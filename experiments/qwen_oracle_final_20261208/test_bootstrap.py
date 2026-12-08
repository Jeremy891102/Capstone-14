"""Guard paired inference and denominator behavior using a hand-checkable example."""
import unittest
import numpy as np
from analyze import Cluster,parsed_bool
class Bootstrap(unittest.TestCase):
 def test_abstentions_keep_class_denominator(self):
  c=Cluster(['a','a','b','b']);truth=np.array([True,False,True,False]);pred=[True,None,'not_visible',False];right=np.array([parsed_bool(p) is bool(t) for p,t in zip(pred,truth)])
  pos,pb=c.rate(right,truth);neg,nb=c.rate(right,~truth)
  self.assertEqual((pos+neg)/2,.5)
  self.assertTrue(np.allclose((pb+nb)/2,.5))
 def test_same_draws_and_identical_paired_difference(self):
  a=Cluster(['a','a','b','c']);b=Cluster(['a','b','c'])
  self.assertTrue(np.array_equal(a.weights,b.weights))
  _,first=a.rate([1,0,1,1],[1,1,1,1]);_,second=a.rate([1,0,1,1],[1,1,1,1])
  self.assertEqual(np.percentile(first-second,[2.5,97.5]).tolist(),[0,0])
if __name__=='__main__':unittest.main()
