"""Evidence-constrained feedback repair v2. Additive replacement of feedback_repair.py."""
import re

CONSTRAINTS={
 'problem':'The student has ALREADY named student club treasurers. Do not request a different or narrower audience. Focus only on adding a measurable budget, time, or capacity constraint.',
 'communication':'The student wrote only "Open the file". This is inadequate. Do not praise it as good, clear, actionable, or nearly sufficient. Explain the filename, application, and first step.',
 'ai_use':'The student documented an AI task, but not a human check. Do not deny AI use. Require a concrete check against source data and the decision made.'}

def contradictions(text,case):
 t=' '.join(str(text).lower().split());key=case['competency'];bad=[]
 if key=='problem':
  sentences=re.split(r'(?<=[.!?])\s+',t)
  if any((re.search(r'(?:lack|missing|not|without|no clear|no specific).{0,65}(?:audience|user|target group|who will)',sent) or re.search(r'(?:audience|user|target group).{0,35}(?:missing|not identified|unclear|unspecified)',sent)) and not re.search(r'\b(?:already identifies|already identified|has identified|already named)\b',sent) for sent in sentences):bad.append('false_missing_audience')
  if re.search(r'\b(?:identify|specify|define|narrow|clarify|choose)\b.{0,65}\b(?:audience|user|who will|target group)\b',t) and not re.search(r'\b(?:already identifies|has identified|already named)\b',t):bad.append('unnecessary_audience_refinement')
 elif key=='communication':
  if re.search(r'(?:your|the|these)\s+(?:original\s+)?(?:instruction|instructions|steps|submission)\s+(?:was|were|is|are|looks?|seems?)\s+(?:(?:already|quite|pretty|fairly|mostly|generally)\s+)?(?:good|clear|helpful|actionable|adequate|sufficient|fine|on track)',t):bad.append('unsupported_praise')
  if re.search(r'\b(?:good|clear|actionable|adequate|sufficient|on track)\b.{0,60}\b(?:but|however|could be|would be)\b',t):bad.append('softened_unsupported_praise')
 elif key=='ai_use':
  if re.search(r'(?:did not|never|didn.t)\s+(?:use|ask|consult)\s+ai',t):bad.append('false_denial_of_ai_use')
  if re.search(r'\[(?:insert|describe|your|specific|example)[^\]]*\]|<insert[^>]*>|\bplaceholder\b',t):bad.append('unfilled_placeholder')
 return list(dict.fromkeys(bad))

def repair(case,original,initial_issues,model=None,base_validator=None):
 result={'status':'not_attempted','original_feedback':original,'original_issues':list(initial_issues),'proposed_feedback':None,'repair_issues':[],'instructor_review_required':True,'instructor_decision':'pending','final_feedback_policy':'retain_existing_approved_fallback'}
 if case.get('competency') not in CONSTRAINTS:
  result['status']='unsupported_competency';return result
 if model is None:
  result['status']='model_unavailable';return result
 try:
  prompt={'case':case,'original_feedback':original,'initial_issues':initial_issues,'nonnegotiable_constraints':CONSTRAINTS[case['competency']]}
  candidate=model(prompt)
  if not isinstance(candidate,str):raise ValueError('Repair must be text')
  result['proposed_feedback']=candidate[:4000]
  issues=contradictions(candidate,case)
  if len(candidate.split())<25:issues.append('too_short')
  if base_validator is not None:
   verdict=base_validator(candidate,case)
   result['base_validation']=verdict
   if not verdict.get('passed'):issues.append('base_validation_failed')
  result['repair_issues']=issues
  result['status']='proposed_for_instructor_review' if not issues else 'repair_rejected'
 except Exception as exc:
  result['status']='repair_error';result['error_type']=type(exc).__name__
 return result


def propose(case,raw,check,model,validator):
 """Backward-compatible entrypoint used by existing v9_feedback.py."""
 issues=check.get('issues') or check.get('evidence_consistency',{}).get('contradictions',[]) or [check.get('reason','initial rejection')]
 def generate(prompt):
  if not hasattr(model,'generate_repair'):raise ValueError('Model repair unavailable')
  return model.generate_repair(case,raw,prompt['initial_issues'])
 r=repair(case,raw,issues,generate if hasattr(model,'generate_repair') else None,validator)
 return {'status':r['status'],'original_status':'evidence_rejected' if not check.get('evidence_consistency',{}).get('passed',True) else 'quality_rejected','original_issues':r['original_issues'],'proposed_feedback':r['proposed_feedback'],'validation':r.get('base_validation'),'repair_issues':r['repair_issues'],'instructor_review_required':True,'instructor_decision':'pending','final_feedback_policy':'retain_existing_approved_fallback'}
