"""V4.7 structured concept verifier. Evidence-linked claims, fail-closed.
A local model extracts a canonical relationship and an exact passage. The Python
verifier checks grounding and relationship against a frozen concept contract.
"""
import json,re
CONTRACTS={
 'dcf':{'concept':'discount_rate_present_value','correct':'inverse','incorrect':'direct'},
 'externality':{'concept':'negative_production_externality','correct':'market_above_efficient','incorrect':'market_below_efficient'},
 'var':{'concept':'var_tail_loss','correct':'loss_can_exceed_var','incorrect':'var_caps_loss'}}
ALLOWED={k:{'correct','incorrect','ambiguous'} for k in CONTRACTS}

def json_object(raw):
 decoder=json.JSONDecoder()
 for i,c in enumerate(raw):
  if c=='{':
   try:
    obj,_=decoder.raw_decode(raw[i:])
    if isinstance(obj,dict):return obj
   except ValueError:pass
 raise ValueError('No valid JSON object')

def verify(domain,explanation,raw):
 result={'prediction':'ambiguous','status':'abstain','reason':'unverified_extraction','claim':None,'grounded':False}
 if domain not in CONTRACTS:return {**result,'reason':'unknown_domain'}
 try:
  obj=json_object(raw)
  concept=obj.get('concept');relation=obj.get('relationship');quote=obj.get('quote')
  if concept!=CONTRACTS[domain]['concept'] or relation not in (CONTRACTS[domain]['correct'],CONTRACTS[domain]['incorrect'],'unspecified') or not isinstance(quote,str):
   return {**result,'reason':'invalid_schema'}
  # Exact contiguous passage; reject fabricated evidence, even if concept is correct.
  if not quote.strip() or ' '.join(quote.split()).casefold() not in ' '.join(explanation.split()).casefold():
   return {**result,'reason':'ungrounded_quote'}
  if len(quote.split())<4:return {**result,'reason':'quote_too_short'}
  result.update(claim={'concept':concept,'relationship':relation,'quote':quote},grounded=True)
  if relation=='unspecified':return {**result,'reason':'relationship_unspecified'}
  return {**result,'prediction':'correct' if relation==CONTRACTS[domain]['correct'] else 'incorrect','status':'structured_match','reason':'grounded_canonical_relation'}
 except (ValueError,TypeError):return {**result,'reason':'invalid_json'}

class LocalExtractor:
 def __init__(self,model='Qwen/Qwen2.5-1.5B-Instruct'):
  from transformers import pipeline
  import torch
  torch.set_num_threads(4)
  self.pipe=pipeline('text-generation',model=model,device=-1,torch_dtype='auto')
  for key in ('temperature','top_p','top_k'):setattr(self.pipe.model.generation_config,key,None)
 def extract(self,domain,text,previous=None):
  c=CONTRACTS[domain]
  prompt={'concept':c['concept'],'valid_relationships':[c['correct'],c['incorrect'],'unspecified'],'explanation':text,'previous_error':previous,'task':'Return one JSON object with concept, relationship, quote. Quote must be an EXACT contiguous passage from explanation supporting the chosen relationship. If direction is not asserted or unclear use unspecified. Do not copy a principle not in the explanation.'}
  raw=self.pipe([{'role':'system','content':'Extract claims from the text only. Return JSON, no markdown. Never infer from domain knowledge what the passage did not assert.'},{'role':'user','content':json.dumps(prompt)}],max_new_tokens=180,do_sample=False,return_full_text=False,pad_token_id=self.pipe.tokenizer.eos_token_id)[0]['generated_text']
  return str(raw[-1].get('content','') if isinstance(raw,list) else raw)

def evaluate(rows,extractor):
 details=[]
 for case in rows:
  attempts=[];final=None
  for n in range(2):
   try:raw=extractor.extract(case['domain'],case['explanation'],attempts[-1]['verification']['reason'] if attempts else None)
   except Exception as exc:raw='';error=type(exc).__name__
   verdict=verify(case['domain'],case['explanation'],raw)
   if not raw:verdict['reason']='model_error_'+error
   attempts.append({'attempt':n+1,'raw':raw[:2500],'verification':verdict})
   final=verdict
   if verdict['status']=='structured_match' or verdict['reason']=='relationship_unspecified':break
  details.append({**case,'prediction':final['prediction'],'matched':case['label']==final['prediction'],'attempts':attempts,'instructor_oversight':True})
 return details

def metrics(details):
 labels=('correct','incorrect','ambiguous')
 confusion={truth:{pred:sum(x['label']==truth and x['prediction']==pred for x in details) for pred in labels} for truth in labels}
 n=lambda truth:sum(x['label']==truth for x in details)
 ratio=lambda a,b: a/b if b else None
 return {'cases':len(details),'overall_accuracy':sum(x['matched'] for x in details)/len(details),'incorrect_detection_recall':ratio(confusion['incorrect']['incorrect'],n('incorrect')),'false_rejection_rate':ratio(confusion['correct']['incorrect'],n('correct')),'correct_recognition':ratio(confusion['correct']['correct'],n('correct')),'ambiguous_recognition':ratio(confusion['ambiguous']['ambiguous'],n('ambiguous')),'incorrect_approved_as_correct':confusion['incorrect']['correct'],'abstentions':sum(x['prediction']=='ambiguous' for x in details),'confusion':confusion,'by_split':{split:{'cases':sum(x['split']==split for x in details),'accuracy':sum(x['split']==split and x['matched'] for x in details)/sum(x['split']==split for x in details) if any(x['split']==split for x in details) else None} for split in ('development','holdout')},'note':'Model extraction plus exact quote grounding; a correct canonical label does not certify all claims in the prose.'}
