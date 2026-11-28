import unittest
import test_verified_brokers as fixture

class BrokerApplicationVisibilityTests(unittest.TestCase):
 setUp=fixture.VerifiedBrokerTests.setUp
 token=fixture.VerifiedBrokerTests.token
 headers=fixture.VerifiedBrokerTests.headers
 admin_headers=fixture.VerifiedBrokerTests.admin_headers
 get_user=fixture.VerifiedBrokerTests.get_user
 application=fixture.VerifiedBrokerTests.application
 def test_new_application_is_pending_in_directory_and_home_summary(self):
  before=self.client.get('/admin/summary',headers=self.admin_headers()).json()['brokers']['pending']
  response=self.client.post('/broker/apply',json=self.application())
  self.assertEqual(response.status_code,201,response.text)
  reference=response.json()['application_id'];self.assertTrue(reference.startswith('broker_'))
  pending=self.client.get('/admin/brokers?status=pending',headers=self.admin_headers()).json()['brokers']
  self.assertTrue(any(row['id']==reference and row['approval_status']=='pending' and not row['is_active'] for row in pending))
  after=self.client.get('/admin/summary',headers=self.admin_headers()).json()['brokers']['pending']
  self.assertEqual(after,before+1)
 def test_duplicate_approved_email_does_not_create_or_reset_an_application(self):
  row=self.db.rows['brokers'][0];before=len(self.db.rows['brokers'])
  response=self.client.post('/broker/apply',json={**self.application(),'email':row['email']})
  self.assertEqual(response.status_code,409)
  self.assertIn('No new application was submitted',response.json()['detail'])
  self.assertNotIn('application_id',response.json())
  self.assertEqual(row['approval_status'],'approved');self.assertTrue(row['is_active'])
  self.assertEqual(len(self.db.rows['brokers']),before);self.db.auth.admin.create_user.assert_not_called()
 def test_duplicate_phone_does_not_queue_a_second_application(self):
  response=self.client.post('/broker/apply',json={**self.application(),'phone':self.db.rows['brokers'][0]['phone']})
  self.assertEqual(response.status_code,409);self.db.auth.admin.create_user.assert_not_called()
  self.assertEqual(len(self.db.rows['brokers']),2)
 def test_application_help_and_success_reference_are_not_private_account_details(self):
  response=self.client.get('/broker/apply')
  self.assertEqual(response.status_code,200)
  self.assertIn('Application not submitted',response.text)
  self.assertIn('apnaghar_broker_applications_updated',response.text)
  self.assertNotIn('auth_user_id',response.text)

if __name__=='__main__':unittest.main()
