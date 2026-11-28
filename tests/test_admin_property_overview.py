import unittest
from unittest.mock import patch
import test_verified_brokers as fixture
from api.admin_overview import _purpose

class AdminPropertyOverviewTests(unittest.TestCase):
 setUp=fixture.VerifiedBrokerTests.setUp
 token=fixture.VerifiedBrokerTests.token
 headers=fixture.VerifiedBrokerTests.headers
 admin_headers=fixture.VerifiedBrokerTests.admin_headers
 get_user=fixture.VerifiedBrokerTests.get_user
 def listing(self,id,status,area='Boring Road',purpose='Resale',city='Patna'):
  return {'id':id,'status':status,'area_name':area,'city':city,'transaction':{'transaction_type':purpose} if purpose else {}}
 def deal(self,id,kind,city='Patna'):
  return {'id':id,'transaction_type':kind,'property_id':None,'property_snapshot':{'city':city}}
 def overview(self):
  response=self.client.get('/admin/overview',headers=self.admin_headers())
  self.assertEqual(response.status_code,200,response.text);return response.json()
 def test_real_statuses_rental_purpose_and_localities_are_distinct(self):
  self.db.rows['properties']=[self.listing('a','available'),self.listing('b','available',' boring ROAD ','Rent'),
   self.listing('c','sold','Kankarbagh'),self.listing('d','rented','Kankarbagh'),self.listing('e','booked','Danapur'),
   self.listing('f','removed',None),self.listing('g','available','Danapur',None),self.listing('h','available',city='Elsewhere')]
  self.db.rows['property_transactions']=[self.deal('one','purchase'),self.deal('two','purchase'),self.deal('three','rent'),self.deal('other','rent','Elsewhere')]
  result=self.overview();counts=result['listings']
  self.assertEqual(counts,{'total':7,'available':3,'sold':1,'rented':1,'booked':1,'off_market':1,'available_for_sale':1,'available_for_rent':1,'available_unspecified':1})
  self.assertEqual(result['completed'],{'purchases':2,'rentals':1})
  self.assertEqual(next(row for row in result['areas'] if row['area']=='Boring Road')['total'],2)
  self.assertTrue(any(row['area']=='Area not specified' for row in result['areas']))
  self.assertEqual(sum(area['total'] for area in result['areas']),7)
  self.assertEqual(result['city'],'Patna')
 def test_empty_inventory_is_zero_not_a_database_error(self):
  self.db.rows['properties']=[];self.db.rows['property_transactions']=[]
  result=self.overview()
  self.assertTrue(all(value==0 for value in result['listings'].values()))
  self.assertEqual(result['areas'],[]);self.assertEqual(result['completed'],{'purchases':0,'rentals':0})
 def test_pagination_counts_more_than_the_default_supabase_row_cap(self):
  self.db.rows['properties']=[self.listing(str(i),'available',purpose='Rental') for i in range(1301)]
  self.db.rows['property_transactions']=[self.deal(str(i),'rent') for i in range(1101)]
  result=self.overview();self.assertEqual(result['listings']['total'],1301)
  self.assertEqual(result['listings']['available_for_rent'],1301);self.assertEqual(result['completed']['rentals'],1101)
 def test_completed_records_survive_listing_removal(self):
  self.db.rows['properties']=[];self.db.rows['property_transactions']=[self.deal('previous','purchase')]
  result=self.overview();self.assertEqual(result['listings']['sold'],0);self.assertEqual(result['completed']['purchases'],1)
 def test_only_admin_can_read_property_statistics(self):
  self.assertEqual(self.client.get('/admin/overview').status_code,401)
  self.assertEqual(self.client.get('/admin/overview',headers=self.headers()).status_code,403)
 def test_database_error_does_not_fabricate_zero_totals(self):
  with patch('api.staff_auth.service_client',side_effect=RuntimeError('DB unavailable')):
   response=self.client.get('/admin/overview',headers=self.admin_headers())
  self.assertEqual(response.status_code,503);self.assertNotIn('listings',response.json())
 def test_rental_aliases_and_unspecified_purpose_are_not_assumed_sales(self):
  for value in ('Rent','Rental','FOR RENT','for_lease','For-Rental'):
   self.assertEqual(_purpose({'transaction_type':value}),'rent')
  self.assertEqual(_purpose({'transaction_type':'Resale'}),'sale')
  for value in ({},None,{'transaction_type':'unknown'}):self.assertEqual(_purpose(value),'unspecified')

if __name__=='__main__':unittest.main()
