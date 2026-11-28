import unittest
from unittest.mock import patch
from html.parser import HTMLParser
import test_verified_brokers as fixture

class NavigationParser(HTMLParser):
 def __init__(self):super().__init__();self.links=[]
 def handle_starttag(self,tag,attrs):
  if tag=='a':self.links.append(dict(attrs))

class AdminNavigationTests(unittest.TestCase):
 setUp=fixture.VerifiedBrokerTests.setUp
 token=fixture.VerifiedBrokerTests.token
 headers=fixture.VerifiedBrokerTests.headers
 admin_headers=fixture.VerifiedBrokerTests.admin_headers
 get_user=fixture.VerifiedBrokerTests.get_user
 def test_each_admin_page_has_its_own_navigation_and_active_state(self):
  for route in ('/admin','/admin/properties','/admin/brokers/manage'):
   response=self.client.get(route,headers=self.admin_headers());self.assertEqual(response.status_code,200,response.text)
   parser=NavigationParser();parser.feed(response.text)
   for target in ('/admin','/admin/properties','/admin/brokers/manage'):
    self.assertTrue(any(link.get('href')==target for link in parser.links))
   active=[link['href'] for link in parser.links if link.get('aria-current')=='page']
   self.assertEqual(active,[route])
   self.assertNotIn('{{',response.text)
 def test_home_contains_only_summary_and_navigation(self):
  response=self.client.get('/admin',headers=self.admin_headers())
  self.assertIn('id="home-total"',response.text);self.assertIn('id="home-pending"',response.text)
  for marker in ('id="review-dialog"','id="search"','id="area-rows"','id="list"'):
   self.assertNotIn(marker,response.text)
  self.assertIn('/static/admin/home.js',response.text)
  self.assertNotIn('/static/admin/brokers.js',response.text)
 def test_property_and_broker_details_are_on_separate_pages(self):
  properties=self.client.get('/admin/properties',headers=self.admin_headers()).text
  brokers=self.client.get('/admin/brokers/manage',headers=self.admin_headers()).text
  self.assertIn('id="area-rows"',properties);self.assertNotIn('id="review-dialog"',properties)
  self.assertIn('id="review-dialog"',brokers);self.assertIn('id="search"',brokers)
  self.assertNotIn('id="property-total"',brokers)
 def test_all_new_pages_and_summary_require_admin(self):
  for route in ('/admin','/admin/properties','/admin/brokers/manage','/admin/summary'):
   self.assertEqual(self.client.get(route).status_code,401)
   self.assertEqual(self.client.get(route,headers=self.headers()).status_code,403)
 def test_home_summary_has_exact_counts_without_personal_or_detailed_data(self):
  self.db.rows['brokers']=[{'id':str(i),'approval_status':'pending'} for i in range(501)]+[{'id':'approved','approval_status':'approved'}]
  self.db.rows['properties']=[{'id':'one','city':'Patna','status':'sold','transaction':{}}]
  # Home does not query the completed-deal ledger.
  original=self.db.table
  def table(name):
   if name=='property_transactions':raise AssertionError('Home fetched deal history')
   return original(name)
  self.db.table=table
  response=self.client.get('/admin/summary',headers=self.admin_headers())
  self.assertEqual(response.status_code,200,response.text)
  data=response.json();self.assertEqual(data['properties'],{'total':1,'available':0,'sold':1,'rented':0})
  self.assertEqual(data['brokers'],{'pending':501,'approved':1})
  self.assertNotIn('areas',data);self.assertNotIn('completed',data);self.assertNotIn('email',response.text)
 def test_failed_summary_does_not_return_false_zero_counts(self):
  with patch('api.staff_auth.service_client',side_effect=RuntimeError('DB offline')):
   response=self.client.get('/admin/summary',headers=self.admin_headers())
  self.assertEqual(response.status_code,503)
 def test_shared_asset_route_only_serves_allowlisted_files(self):
  for asset in ('styles.css','common.js','home.js','properties.js','brokers.js'):
   self.assertEqual(self.client.get('/static/admin/'+asset).status_code,200)
  self.assertEqual(self.client.get('/static/admin/.env').status_code,404)
  self.assertEqual(self.client.get('/static/admin/unknown.js').status_code,404)

if __name__=='__main__':unittest.main()
