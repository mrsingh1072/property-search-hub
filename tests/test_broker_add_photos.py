import unittest
from unittest.mock import patch
import test_verified_brokers as fixture
from broker.upload_handler import normalize_row


class BrokerAddPhotosTests(unittest.TestCase):
    setUp = fixture.VerifiedBrokerTests.setUp
    token = fixture.VerifiedBrokerTests.token
    headers = fixture.VerifiedBrokerTests.headers
    get_user = fixture.VerifiedBrokerTests.get_user

    def test_add_page_renders_photo_picker_and_script(self):
        response = self.client.get('/broker/add', headers=self.headers())
        self.assertEqual(response.status_code, 200, response.text)
        self.assertIn('id="property-photos"', response.text)
        self.assertIn('Retry failed photos', response.text)
        self.assertIn('id="property-form"', response.text)

    def test_form_payload_keeps_locality_transaction_and_amenities(self):
        payload = {'property_type': 'Flat', 'price_inr': 5000000, 'address': 'Plot 42, Boring Road',
                   'area_name': 'Boring Road', 'transaction_type': 'Resale', 'amenities': 'Lift, Parking'}
        with patch('api.main.create_property_from_fields', return_value={'ok': True, 'property_id': 'new-listing'}) as create:
            response = self.client.post('/broker/property', headers=self.headers(), json=payload)
        self.assertEqual(response.status_code, 200, response.text)
        fields = create.call_args.args[0]
        normalized = normalize_row(fields, 'a')
        self.assertEqual(normalized['location']['area_name'], 'Boring Road')
        self.assertEqual(normalized['metadata']['raw_full_address'], 'Plot 42, Boring Road')
        self.assertEqual(normalized['transaction']['transaction_type'], 'Resale')
        self.assertEqual(normalized['amenities'], ['Lift', 'Parking'])
        self.assertEqual(create.call_args.kwargs['broker_id'], 'a')

    def test_uploaded_photo_is_customer_listing_cover(self):
        row = self.db.rows['properties'][0]
        row.update(city='Patna', price_inr=5000000, area_name='Boring Road')
        url = 'https://storage.example.invalid/property-images/front.jpg'
        with patch('api.main.upload_property_image', return_value=url):
            response = self.client.post('/properties/properties-a/images', headers=self.headers(),
                files={'file': ('front.jpg', b'photo-test-bytes', 'image/jpeg')})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()['image_url'], url)
        browse = self.client.get('/api/properties/browse')
        self.assertEqual(browse.status_code, 200, browse.text)
        listing = next(p for p in browse.json()['properties'] if p['id'] == 'properties-a')
        self.assertEqual(listing['hero_img'], url)

    def test_invalid_photo_does_not_touch_storage(self):
        with patch('api.main.upload_property_image') as storage:
            response = self.client.post('/properties/properties-a/images', headers=self.headers(),
                files={'file': ('notes.txt', b'notes', 'text/plain')})
        self.assertEqual(response.status_code, 400)
        storage.assert_not_called()


if __name__ == '__main__':
    unittest.main()
