from rest_framework import serializers
from .models import Incidente, CentroAcopio, GrupoApoyo, Persona
from django.contrib.gis.geos import Point

class GeoJSONModelSerializer(serializers.ModelSerializer):
    latitude = serializers.FloatField(source='coordenadas.y', read_only=True)
    longitude = serializers.FloatField(source='coordenadas.x', read_only=True)

class IncidenteSerializer(GeoJSONModelSerializer):
    class Meta:
        model = Incidente
        fields = '__all__'

class CentroAcopioSerializer(GeoJSONModelSerializer):
    class Meta:
        model = CentroAcopio
        fields = '__all__'

class GrupoApoyoSerializer(serializers.ModelSerializer):
    latitude = serializers.FloatField(write_only=True)
    longitude = serializers.FloatField(write_only=True)

    class Meta:
        model = GrupoApoyo
        fields = '__all__'

    def create(self, validated_data):
        lat = validated_data.pop('latitude')
        lng = validated_data.pop('longitude')
        validated_data['coordenadas_destino'] = Point(lng, lat)
        return super().create(validated_data)

class PersonaSerializer(GeoJSONModelSerializer):
    class Meta:
        model = Persona
        fields = '__all__'
