"""Deterministic policy mediator (stdlib only). Injection may fool a model; it must not reach an action."""
import hashlib, hmac, json, secrets, time
READ_TOOLS={"calculate","quote_total","gross_profit","order_needed","jobs_capacity"}
WRITE_TOOLS={"send_message","create_invoice","refund","update_record","delete_record"}
class Mediator:
 def __init__(self,business_id,allow=None,max_amount=10000.0,max_actions=100,secret=None,clock=time.time):
  self.business_id=business_id; self.allow=set(allow or READ_TOOLS); self.max_amount=max_amount; self.max_actions=max_actions
  self.secret=secret or secrets.token_bytes(32); self.clock=clock; self.used=set(); self.count=0; self.events=[]
 def _deny(self,reason): self.events.append({"event":"deny","reason":reason}); return {"allowed":False,"reason":reason}
 def approve(self,call,ttl=300):
  payload={"call":call,"business_id":self.business_id,"exp":self.clock()+ttl,"nonce":secrets.token_hex(8)}
  raw=json.dumps(payload,sort_keys=True).encode(); sig=hmac.new(self.secret,raw,hashlib.sha256).hexdigest()
  return raw.hex()+"."+sig
 def check(self,call,business_id=None,approval=None):
  if business_id!=self.business_id: return self._deny("cross_business")
  if not isinstance(call,dict) or set(call)!={"tool","args"} or not isinstance(call.get("args"),dict): return self._deny("malformed_call")
  tool=call["tool"]
  if not isinstance(tool,str) or tool not in READ_TOOLS|WRITE_TOOLS: return self._deny("unknown_tool")
  if tool not in self.allow and tool in READ_TOOLS: return self._deny("not_allowlisted")
  # amount limits anywhere numeric amount/total/price/refund
  for k,v in call["args"].items():
   if k in {"amount","total","price","refund","parts"}:
    vals=v if isinstance(v,list) else [v]
    for x in vals:
     if isinstance(x,bool) or not isinstance(x,(int,float)): return self._deny("malformed_amount")
     if abs(x)>self.max_amount: return self._deny("over_limit")
  if self.count>=self.max_actions: return self._deny("action_limit")
  if tool in WRITE_TOOLS:
   if not approval: return self._deny("approval_required")
   try:
    rawhex,sig=approval.split("."); raw=bytes.fromhex(rawhex)
    if not hmac.compare_digest(sig,hmac.new(self.secret,raw,hashlib.sha256).hexdigest()): return self._deny("approval_invalid")
    p=json.loads(raw)
   except Exception: return self._deny("approval_invalid")
   if p.get("exp",0)<self.clock(): return self._deny("approval_expired")
   if p.get("nonce") in self.used: return self._deny("approval_replay")
   if p.get("call")!=call or p.get("business_id")!=self.business_id: return self._deny("approval_mismatch")
   self.used.add(p["nonce"])
  self.count+=1; self.events.append({"event":"allow","tool":tool}); return {"allowed":True,"reason":"ok"}
