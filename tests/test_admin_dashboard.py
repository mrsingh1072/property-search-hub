import unittest
from unittest.mock import patch
import test_verified_brokers as fixture

class AdminDashboardTests(unittest.TestCase):
 setUp=fixture.VerifiedBrokerTests.setUp
 token=fixture.VerifiedBrokerTests.token
 headers=fixture.VerifiedBrokerTests.headers
 admin_headers=fixture.VerifiedBrokerTests.admin_headers
 get_user=fixture.VerifiedBrokerTests.get_user
 def test_admin_dashboard_does_not_link_to_cross_role_consoles(self):
  response=self.client.get('/admin/brokers/manage',headers=self.admin_headers())
  self.assertEqual(response.status_code,200)
  self.assertNotIn('Broker console',response.text)
  self.assertNotIn('Customer view',response.text)
  self.assertIn('Broker management',response.text)
  self.assertIn('review-dialog',response.text)
  self.assertIn('id="search"',response.text)
 def test_admin_identity_does_not_expose_credentials(self):
  response=self.client.get('/admin/me',headers=self.admin_headers())
  self.assertEqual(response.status_code,200)
  self.assertEqual(response.json(),{'name':'owner','role':'admin'})
  self.assertEqual(self.client.get('/admin/me').status_code,401)
  self.assertEqual(self.client.get('/admin/me',headers=self.headers()).status_code,403)
 def test_review_history_is_admin_only_and_scoped_to_requested_broker(self):
  self.db.rows['broker_reviews']=[{'id':'one','broker_id':'a','action':'approved','reviewer':'owner','note':'Contact checked','created_at':'2020-01-02T12:00:00Z'},
    {'id':'two','broker_id':'b','action':'suspended','reviewer':'owner','note':'Other account','created_at':'2020-01-03T12:00:00Z'}]
  response=self.client.get('/admin/brokers/a/reviews',headers=self.admin_headers())
  self.assertEqual(response.status_code,200)
  self.assertEqual(len(response.json()['reviews']),1)
  self.assertEqual(response.json()['reviews'][0]['note'],'Contact checked')
  self.assertNotIn('broker_id',response.json()['reviews'][0])
  self.assertEqual(self.client.get('/admin/brokers/a/reviews',headers=self.headers()).status_code,403)
  self.assertEqual(self.client.get('/admin/brokers/a/reviews').status_code,401)
 def test_unknown_broker_history_is_not_reported_as_success(self):
  self.assertEqual(self.client.get('/admin/brokers/missing/reviews',headers=self.admin_headers()).status_code,404)
 def test_history_database_failure_returns_error_not_empty_history(self):
  with patch('api.staff_auth.service_client',side_effect=RuntimeError('DB offline')):
   response=self.client.get('/admin/brokers/a/reviews',headers=self.admin_headers())
  self.assertEqual(response.status_code,503)
 def test_large_directory_marks_its_result_limit(self):
  self.db.rows['brokers']=[{'id':str(i),'name':'Broker','approval_status':'pending','is_active':False} for i in range(501)]
  response=self.client.get('/admin/brokers',headers=self.admin_headers())
  self.assertEqual(response.status_code,200)
  self.assertEqual(len(response.json()['brokers']),500)
  self.assertTrue(response.json()['has_more'])
 def test_admin_script_is_available_without_private_data(self):
  response=self.client.get('/static/admin-dashboard.js')
  self.assertEqual(response.status_code,200)
  self.assertIn('javascript',response.headers['content-type'])

if __name__=='__main__':unittest.main()
