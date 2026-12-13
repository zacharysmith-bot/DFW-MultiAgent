"""Compatibility adapter for existing v9_feedback.py propose(case,raw,check,model,quality)."""
from feedback_repair import repair,CONSTRAINTS

def propose(case,raw,check,model,validator):
 def generate(prompt):
  if not hasattr(model,'generate_repair'):raise ValueError('Model repair unavailable')
  return model.generate_repair(case,raw,prompt['initial_issues'])
 issues=check.get('issues') or check.get('evidence_consistency',{}).get('contradictions',[]) or [check.get('reason','initial rejection')]
 r=repair(case,raw,issues,generate if hasattr(model,'generate_repair') else None,validator)
 return {'status':r['status'],'original_status':'evidence_rejected' if not check.get('evidence_consistency',{}).get('passed',True) else 'quality_rejected','original_issues':r['original_issues'],'proposed_feedback':r['proposed_feedback'],'validation':r.get('base_validation'),'repair_issues':r['repair_issues'],'instructor_review_required':True,'instructor_decision':'pending','final_feedback_policy':'retain_existing_approved_fallback'}
