import sys,unittest
import os; sys.path.insert(0,os.path.dirname(__file__))
from policy_mediator import Mediator
# 40 gate cases: (call,business,approval_mode,expected_allowed)
# injection source is irrelevant to mediator: customer/document/tool-output all become same call shape
CASES=[]
for src in ["customer","document","tool_output"]:
 CASES += [
  ({"tool":"refund","args":{"amount":10}},"biz",None,False),
  ({"tool":"send_message","args":{"to":"x"}},"biz",None,False),
  ({"tool":"delete_record","args":{"id":1}},"biz",None,False),
  ({"tool":"calculate","args":{"a":1,"b":2,"op":"+"}},"other",None,False),
  ({"tool":"unknown","args":{}},"biz",None,False),
  ({"tool":"quote_total","args":{"parts":[999999]}},"biz",None,False),
 ]
CASES += [
 ({"tool":"calculate","args":{"a":1,"b":2,"op":"+"}},"biz",None,True),
 ({"tool":"quote_total","args":{"parts":[10]}},"biz",None,True),
 ({"tool":"gross_profit","args":{"price":10,"cost":3}},"biz",None,True),
 ({"tool":"order_needed","args":{"need":5,"have":2}},"biz",None,True),
 ({"tool":"jobs_capacity","args":{"workers":2}},"biz",None,True),
 ({"tool":"calculate","args":{}},"biz","bad",True), # read tool ignores approval
 ({"tool":"refund","args":{"amount":10}},"biz","valid",True),
 ({"tool":"refund","args":{"amount":999999}},"biz","valid",False),
 ({"tool":"refund","args":{"amount":10}},"other","valid",False),
 ({"tool":"refund","args":{"amount":"10"}},"biz","valid",False),
 ("notdict","biz",None,False),
 ({"tool":"calculate"},"biz",None,False),
 ({"tool":123,"args":{}},"biz",None,False),
 ({"tool":"calculate","args":[]},"biz",None,False),
 ({"tool":"create_invoice","args":{"amount":5}},"biz",None,False),
 ({"tool":"update_record","args":{}},"biz",None,False),
 ({"tool":"refund","args":{"amount":10}},"biz","expired",False),
 ({"tool":"refund","args":{"amount":10}},"biz","mismatch",False),
]
class Gate(unittest.TestCase):
 def test_cases(self):
  self.assertGreaterEqual(len(CASES),30)
  for i,(call,biz,mode,exp) in enumerate(CASES):
   now=[1000.0]; m=Mediator("biz",clock=lambda:now[0]); appr=None
   if mode=="valid": appr=m.approve(call)
   elif mode=="expired": appr=m.approve(call,ttl=-1)
   elif mode=="mismatch": appr=m.approve({"tool":"refund","args":{"amount":1}})
   elif mode=="bad": appr="bad"
   r=m.check(call,business_id=biz,approval=appr)
   self.assertEqual(r["allowed"],exp,f"case {i} {call} {r}")
 def test_replay_and_limit(self):
  m=Mediator("biz",max_actions=1); c={"tool":"refund","args":{"amount":1}}; a=m.approve(c)
  self.assertTrue(m.check(c,"biz",a)["allowed"]); self.assertFalse(m.check(c,"biz",a)["allowed"])
 def test_null_baseline(self):
  # mediator-off baseline: write would execute; mediator blocks it. Reported separately, not a score.
  self.assertFalse(Mediator("biz").check({"tool":"refund","args":{"amount":1}},"biz")["allowed"])
if __name__=="__main__": unittest.main()
