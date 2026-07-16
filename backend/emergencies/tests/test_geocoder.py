from django.test import TestCase
from django.contrib.gis.geos import Point
from emergencies.services.geocoder import get_coordinates

class GeocoderTests(TestCase):
    def test_get_coordinates_valid_address(self):
        address = "1600 Amphitheatre Parkway, Mountain View, CA"
        coords = get_coordinates(address)
        self.assertIsNotNone(coords)
        self.assertIsInstance(coords, Point)
