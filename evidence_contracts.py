"""Domain-independent evidence contracts and conservative claim-level feedback review.
This module does not infer verified facts from arbitrary prose.
"""
from dataclasses import dataclass,asdict
import json

SCHEMA_VERSION='1.0'

def make_contract(case):
    required=('case_id','domain','competency','prompt','response','facts','target')
    missing=[k for k in required if k not in case]
    if missing:raise ValueError('Missing: '+','.join(missing))
    facts=case['facts']
    if not isinstance(facts,list) or not facts:raise ValueError('Facts required')
    seen=set()
    for f in facts:
        if not all(k in f for k in ('id','claim','status','evidence')):raise ValueError('Malformed fact')
        if f['id'] in seen:raise ValueError('Duplicate fact ID')
        seen.add(f['id'])
        if f['status'] not in ('demonstrated','missing','uncertain'):raise ValueError('Invalid fact status')
        if f['status']=='demonstrated' and not f['evidence']:raise ValueError('Demonstrated facts require evidence')
    if case['target'] not in seen:raise ValueError('Target must be a fact ID')
    return {'schema_version':SCHEMA_VERSION,'case_id':case['case_id'],'domain':case['domain'],'competency':case['competency'],'assignment_prompt':case['prompt'],'student_response':case['response'],'facts':facts,'target':case['target'],'instructor_review_required':True}

def validate_claims(contract,claims):
    """Claims must explicitly cite a fact ID and state a known status.
    Unknown or uncertain evidence cannot be promoted to a definitive conclusion.
    """
    facts={f['id']:f for f in contract['facts']};issues=[]
    if not isinstance(claims,list) or not claims:issues.append('No structured claims');claims=[]
    for i,c in enumerate(claims):
        if not isinstance(c,dict):issues.append(f'Claim {i}: not an object');continue
        fid=c.get('fact_id');assertion=c.get('assertion')
        if fid not in facts:issues.append(f'Claim {i}: unknown fact reference');continue
        if assertion not in ('demonstrated','missing','uncertain'):
            issues.append(f'Claim {i}: invalid assertion');continue
        if assertion!=facts[fid]['status']:
            issues.append(f'Claim {i}: contradicts verified status of {fid}')
        if not str(c.get('text','')).strip():issues.append(f'Claim {i}: no explanation')
    return {'passed':not issues,'issues':issues,'instructor_review_required':True}

def prepare_repair(contract,feedback,claims):
    decision=validate_claims(contract,claims)
    return {'contract':contract,'original_feedback':feedback,'original_claims':claims,'validation':decision,'repair_instruction':{'preserve_demonstrated':[f for f in contract['facts'] if f['status']=='demonstrated'],'address_target':next(f for f in contract['facts'] if f['id']==contract['target']),'do_not_invent_requirements':True},'proposed_repair':None,'instructor_decision':'pending'}
