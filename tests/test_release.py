import json,pathlib,re,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
class TestRelease(unittest.TestCase):
 def test_real_v9_data(self):
  demo=json.loads((ROOT/'docs/data/demo_records.json').read_text())
  feedback=json.loads((ROOT/'docs/data/feedback_records.json').read_text())
  self.assertEqual(len(demo),20)
  self.assertEqual(len(feedback),len(demo))
  # Revalidated stored model text: placeholder and weakened-constraint outputs are no longer accepted.
  self.assertEqual(sum(r['validation']=='accepted' for r in demo),1)
  self.assertEqual(sum(r['validation']=='quality_rejected' for r in demo),6)
  for shown,stored in zip(demo,feedback):
   self.assertEqual(shown['student_id'],stored['student_id'])
   self.assertEqual(shown['validation'],stored['ai_status'])
   self.assertEqual(shown['raw_feedback'],stored['raw_ai_feedback'])
   self.assertEqual(shown['final_feedback'],stored['feedback'])
   self.assertNotIn('(missing element)',shown['final_feedback'].lower())
   if shown['validation']!='accepted' and shown['competency']=='problem':
    self.assertIn('The missing element is: a measurable time, budget, or capacity limit.',shown['final_feedback'])
    self.assertNotIn('A specific audience without a measurable',shown['final_feedback'])
  leaked=[r for r in demo if '(missing element)' in r['raw_feedback'].lower()]
  self.assertGreaterEqual(len(leaked),1)
  self.assertTrue(all(r['validation']!='accepted' for r in leaked))
  s16=next(r for r in demo if r['student_id']=='S16')
  self.assertEqual(s16['validation'],'evidence_rejected')
  self.assertTrue(any('measurable constraint' in reason.lower() for reason in s16['reasons']))
  self.assertIn('(missing element)',next(r['raw_feedback'].lower() for r in demo if r['student_id']=='S03'))
 def test_illustrations_labeled_and_distinct(self):
  x=json.loads((ROOT/'docs/data/illustrative_journeys.json').read_text());self.assertEqual(len(x),20)
  self.assertTrue(all('manually constructed' in r['source'] for r in x))
  self.assertTrue(all(r['first_question']!=r['transfer_question'] for r in x))
  for r in x:
   response=r['transfer_response'].lower()
   if r['competency']=='communication':
    self.assertNotIn('shifts.xlsx',response)
    self.assertIn('attendance',response)
    if r['latest_score']==4:
     self.assertIn('attendance.xlsx',response)
     self.assertTrue(any(tool in response for tool in ('excel','google sheets','libreoffice','numbers')))
   elif r['competency']=='problem':
    self.assertNotIn('clinic',response)
    self.assertNotIn('appointment',response)
    if r['latest_score']==4:
     self.assertIn('coordinator',response)
     self.assertRegex(response,r'\d+')
     self.assertRegex(response,r'week')
   elif r['competency']=='ai_use':
    self.assertNotIn('budget chart',response)
    self.assertIn('summary table',response)
    checked=bool(re.search(r'checked|verified|compared|corrected|rejected',response))
    self.assertEqual(checked,r['latest_score']==4)
def test_published_experiment_fallback_kept_raw_model_text(self):
    bundle = json.loads(
        (ROOT / 'docs/data/current_experiment.json').read_text()
    )

    # Identify the currently published experiment dynamically.
    experiment_id = str(bundle['manifest']['experiment_id'])

    archive_path = (
        ROOT / 'docs/data/experiments' / f'{experiment_id}.json'
    )

    self.assertTrue(
        archive_path.exists(),
        f'Archive missing for experiment {experiment_id}'
    )

    archived = json.loads(archive_path.read_text())

    # Current publication must match its own archived record.
    self.assertEqual(bundle, archived)

    # Verify that original AI feedback remains available.
    for record in bundle['records']:
        self.assertIn('ai_status', record)
        self.assertIn('feedback', record)

        if record['ai_status'] != 'accepted':
            self.assertTrue(
                record.get('raw_ai_feedback'),
                'Rejected feedback must preserve original AI text'
            )

            self.assertTrue(
                record.get('approved_instruction'),
                'Rejected feedback must preserve approved instruction'
            )

        if record['ai_status'] == 'accepted':
            self.assertEqual(
                record['feedback'],
                record['raw_ai_feedback']
            )
 def test_static_assets(self):
  for name in ['index.html','style.css','app.js','practice-check.js']:
   self.assertTrue((ROOT/'docs'/name).exists())
  html=(ROOT/'docs/index.html').read_text()
  self.assertIn('practice-check.js',html)
  self.assertIn('Learning Intervention Lab 3.0',html)
  self.assertNotIn('Learning Intervention Lab 2.0',html)
if __name__=='__main__':unittest.main()
