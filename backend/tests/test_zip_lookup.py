import unittest
from app import zip_lookup as z, discovery as d
class ZipLookupTests(unittest.TestCase):
 def test_requires_exact_us_postcode_and_preserves_leading_zero(self):
  calls=[]
  def fetch(path, params):
   calls.append((path, params))
   return [{'properties': {'postcode':'02108','country_code':'ca','result_type':'postcode'}, 'geometry':{'type':'Point','coordinates':[-71,42]}}, {'properties':{'postcode':'02108','country_code':'us','result_type':'postcode','formatted':'Fixture Boston'},'geometry':{'type':'Point','coordinates':[-71.06,42.36]}}]
  result=z.lookup('02108',fetch)
  self.assertEqual(result['zip'],'02108');self.assertEqual(result['latitude'],42.36)
  self.assertEqual(len(calls),1);self.assertEqual(calls[0][1]['filter'],'countrycode:us')
 def test_rejects_invalid_input_without_provider_call(self):
  with self.assertRaises(d.DiscoveryError) as ctx: z.lookup('123',lambda *_:self.fail('unexpected provider call'))
  self.assertEqual(ctx.exception.code,'invalid_zip')
 def test_reports_no_exact_match(self):
  with self.assertRaises(d.DiscoveryError) as ctx: z.lookup('16802',lambda *_:[])
  self.assertEqual(ctx.exception.code,'unresolved_zip')
