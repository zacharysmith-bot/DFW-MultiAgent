"""Evidence-constrained second-pass Qwen repair; proposals never auto-approved."""
import re

def propose(case, raw, check, model, validator):
    """Return provenance-preserving repair metadata. Never silently promote a repair."""
    result={'status':'not_attempted','original_status':'evidence_rejected' if not check['evidence_consistency']['passed'] else 'quality_rejected', 'original_issues':list(check['issues']), 'proposed_feedback':None, 'validation':None, 'instructor_review_required':True}
    if not hasattr(model,'generate_repair'):
        result['status']='model_repair_unavailable';return result
    try:
        candidate=model.generate_repair(case,raw,check['issues'])
        result['proposed_feedback']=str(candidate)[:4000]
        verdict=validator(candidate,case)
        result['validation']=verdict
        result['status']='proposed_for_instructor_review' if verdict['passed'] else 'repair_rejected'
    except Exception as exc:
        result['status']='repair_error';result['error_type']=type(exc).__name__
    return result
