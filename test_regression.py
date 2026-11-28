import unittest, os, base64, threading
from unittest.mock import patch
import fitz
import app
import importer

def f(topic, ids, value='Check contract terms', explanation='See original clauses.', category='important'):
 return {'topic':topic,'value':value,'explanation':explanation,'category':category,'question':'','evidence_ids':ids}

def check(topic, source, **kwargs):
 ps=app.index_passages([source]); ids=[p['id'] for p in ps]
 return app.verify({'findings':[f(topic,ids,**kwargs)]},ps,[topic])

class Regression(unittest.TestCase):
 def test_alternative_fee(self):
  source='2.3. The Early Termination Fee is calculated to be the lesser sum of either:\n2.3.1. The remaining balance of the Licence Fee; or\n2.3.2. Forty percent (40%) of the total Licence Fee.'
  x=check('Early departure',source,value='Full fee plus termination fee')['findings'][0]
  self.assertIn('lower',x['value']);self.assertIn('40%',x['explanation']);self.assertNotIn('Full fee plus',x['value'])
 def test_advance_fee(self):
  x=check('Deposit','4.1. Advance Licence Fee of £200 is non-refundable and credited to the Licence Fee.')
  self.assertEqual(len(x['findings']),1)
 def test_irrelevant_deposit(self):
  self.assertEqual(check('Deposit','Failure to pay instalments permits termination.')['unverified'],['Deposit'])
 def test_irrelevant_bills(self):
  self.assertEqual(check('Bills','LICENCE TO OCCUPY UNIVERSITY ACCOMMODATION\nThe University offers a bedroom and study space.')['unverified'],['Bills'])
 def test_short_rent(self):
  self.assertEqual(len(check('Weekly rent','Rent £150/week.')['findings']),1)
 def test_guarantee(self):
  self.assertEqual(check('Guarantor','The university guarantees accommodation for first-year students.')['unverified'],['Guarantor'])
 def test_annual_rate(self):
  x=check('Payment schedule','7.4: Interest at an annual percentage rate of 3% above base rate for each day outstanding.',value='3% daily interest rate')['findings'][0]
  self.assertIn('annual',x['value']);self.assertIn('3%',x['explanation'])
 def test_cancel_trigger(self):
  x=check('Deposit','8.2: Cancel within 7 days of Accepting it, provided you have not gone into occupation; deposit refunded.',value='7 days before moving in')['findings'][0]
  self.assertIn('acceptance',x['value']);self.assertIn('provided',x['explanation'])
 def test_bad_reference(self):
  self.assertEqual(app.verify({'findings':[f('Bills',['P9999'])]},app.index_passages(['Water is included.']),['Bills'])['unverified'],['Bills'])
 def test_full_doc_review_and_progress(self):
  calls=[]; updates=[]; lock=threading.Lock()
  def fake(key,topics,passages,draft=None):
   with lock: calls.append((topics,len(passages),draft is not None))
   if 'Weekly rent' in topics: return {'findings':[f('Weekly rent',[passages[-1]['id']],value='£150/week')]}
   if 'Bills' in topics and draft is None: return {'findings':[f('Bills',[passages[0]['id']])]}
   return {'findings':[]}
  pages=['LICENCE TO OCCUPY\n\nRent £150/week.']
  with patch.dict(os.environ,{'OPENAI_API_KEY':'fake'}), patch.object(app,'ask_ai',fake):
   result=app.analyze(pages,emit=updates.append)
  self.assertEqual(len(calls),8);self.assertTrue(all(c[1]==2 for c in calls));self.assertEqual(sum(c[2] for c in calls),4)
  self.assertEqual(len(updates),4);self.assertIn('Bills',result['unverified']);self.assertNotIn('Bills',result['missing']);self.assertEqual(result['findings'][0]['value'],'£150/week')
 def test_pdf_import(self):
  d=fitz.open();p=d.new_page();p.insert_text((72,72),'The licence fee is payable in three termly instalments.'); raw=d.tobytes();d.close()
  self.assertIn('licence fee',importer.parse(raw,'application/octet-stream'))
  self.assertIn('licence fee',app.extract({'pdf':base64.b64encode(raw).decode()})[0])
 def test_html_import(self):
  self.assertIn('contract terms',importer.parse(b'<html><main>These are the contract terms for all student residents.</main></html>','text/html'))
 def test_private_block(self):
  with self.assertRaises(ValueError): importer.fetch('http://127.0.0.1/test')

if __name__=='__main__': unittest.main()
