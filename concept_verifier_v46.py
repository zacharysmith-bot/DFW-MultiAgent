"""Conservative, independent concept verification for a bounded synthetic pilot.
Unrecognized claims remain uncertain; this is not a general semantic verifier.
"""
import re
from decimal import Decimal

PRINCIPLES={
 'dcf':{'id':'dcf.discount_rate','correct':'For positive future cash flows held constant, increasing the discount rate decreases present value.', 'example':'For $100 in one year, PV at 5% is $95.24; at 10% it is $90.91.'},
 'externality':{'id':'econ.negative_production_externality','correct':'With a negative production externality and standard assumptions, unregulated market quantity exceeds socially efficient quantity.', 'example':'Because producers do not bear all pollution costs, the unregulated market tends to overproduce.'},
 'var':{'id':'risk.var_tail','correct':'99% one-day VaR is a loss threshold, not a maximum possible loss; losses can exceed it.', 'example':'A $1 million 99% one-day VaR does not rule out a $2 million loss.'}}

# Narrow, explicitly testable directional claims. Unknown language is not automatically certified.
PATTERNS={
 'dcf':[(r'(?:higher|increas\w*|ris\w*)\s+(?:the\s+)?discount\s+rate.{0,95}?(?:higher|increas\w*|rais\w*)\s+(?:the\s+)?present\s+value',False),
        (r'(?:higher|increas\w*|ris\w*)\s+(?:the\s+)?discount\s+rate.{0,95}?(?:lower|decreas\w*|reduc\w*|fall\w*)\s+(?:the\s+)?present\s+value',True),
        (r'(?:higher|increas\w*)\s+discount\s+rate.{0,50}?(?:raises|increases)\s+(?:its\s+)?present\s+value',False)],
 'externality':[(r'(?:socially\s+)?efficient\s+(?:quantity|output).{0,45}?(?:higher|greater|above)\s+than\s+(?:the\s+)?(?:market|unregulated)',False),
                (r'(?:market|unregulated)\s+(?:quantity|output).{0,45}?(?:higher|greater|above|exceeds)\s+(?:than\s+)?(?:the\s+)?(?:socially\s+)?efficient',True)],
 'var':[(r'var.{0,65}?(?:maximum\s+(?:possible\s+)?loss|protective\s+barrier|guarantees?\s+protection)',False),
        (r'losses?\s+(?:can|could|may)\s+exceed\s+(?:the\s+)?var',True),
        (r'var.{0,60}?(?:not\s+(?:the\s+)?maximum|does\s+not\s+cap|not\s+a\s+maximum)',True)]}

def pv(cf,rate,years):
 if cf<=0 or rate<=-1 or years<=0:raise ValueError('positive cash flow, valid rate and horizon required')
 return Decimal(str(cf))/(Decimal('1')+Decimal(str(rate)))**int(years)

def verify(competency,text):
 if competency not in PRINCIPLES:raise ValueError('Unknown competency')
 if not isinstance(text,str) or len(text.split())<12:return {'status':'uncertain','reasons':['insufficient_explanation'],'verified_claims':[]}
 # Segment on sentence boundaries to avoid confusing student misconception quotations with endorsed explanations.
 sentences=re.split(r'(?<=[.!?])\s+',text.lower());findings=[]
 for sentence in sentences:
  # Explicit correction patterns: "not ... increases" are ambiguous and require review.
  for pattern,correct in PATTERNS[competency]:
   if re.search(pattern,sentence,re.I):
    if re.search(r'\b(?:not|incorrect|wrong|misconception|rather than|instead of)\b',sentence):
     findings.append({'sentence':sentence,'status':'uncertain','reason':'negation_or_quotation_context'})
    else:findings.append({'sentence':sentence,'status':'supported' if correct else 'contradiction','reason':'approved_directional_pattern'})
 if any(f['status']=='contradiction' for f in findings):status='rejected'
 elif any(f['status']=='uncertain' for f in findings) or not any(f['status']=='supported' for f in findings):status='uncertain'
 else:status='limited_pattern_pass'
 return {'status':status,'reasons':[f['reason'] for f in findings] or ['no_recognized_principle_claim'],'verified_claims':findings,'independently_certified':False}
