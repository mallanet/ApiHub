import csv
import requests
from django.contrib.gis.geos import Point
from ..models import Persona

def process_hospital_sheets(folder_url):
    pass

def handle_apify_webhook(request):
    data = request.POST.get('data')
    pass
