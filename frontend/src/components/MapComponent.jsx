import React, { useEffect, useState } from 'react';
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet';
import L from 'leaflet';
import axios from 'axios';
import 'leaflet/dist/leaflet.css';

const createIcon = (color) => new L.Icon({
    iconUrl: `https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-${color}.png`,
    shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/0.7.7/images/marker-shadow.png',
    iconSize: [25, 41],
    iconAnchor: [12, 41],
    popupAnchor: [1, -34],
    shadowSize: [41, 41]
});

const RedIcon = createIcon('red');
const GreenIcon = createIcon('green');
const BlueIcon = createIcon('blue');

const MapComponent = () => {
    const [data, setData] = useState({ incidentes: [], centros: [], grupos: [] });

    const fetchData = async () => {
        try {
            const [resInc, resCent, resGru] = await Promise.all([
                axios.get('/api/incidentes/'),
                axios.get('/api/centros-acopio/'),
                axios.get('/api/grupos-apoyo/')
            ]);
            setData({ incidentes: resInc.data, centros: resCent.data, grupos: resGru.data });
        } catch (err) {
            console.error("Error fetching data", err);
        }
    };

    useEffect(() => {
        fetchData();
        const interval = setInterval(fetchData, 60000);
        return () => clearInterval(interval);
    }, []);

    return (
        <MapContainer center={[10.4806, -66.8983]} zoom={7} style={{ height: '100vh', width: '100%' }}>
            <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
            
            {data.incidentes.map(inc => (
                <Marker key={inc.id} position={[inc.latitude, inc.longitude]} icon={RedIcon}>
                    <Popup>
                        <strong>⚠️ {inc.tipo}</strong><br/>
                        Urgencia: {inc.nivel_urgencia}<br/>
                        {inc.descripcion}
                    </Popup>
                </Marker>
            ))}

            {data.centros.map(centro => (
                <Marker key={centro.id} position={[centro.latitude, centro.longitude]} icon={GreenIcon}>
                    <Popup>
                        <strong>📦 {centro.nombre}</strong><br/>
                        Necesita: {centro.necesidades_actuales}
                    </Popup>
                </Marker>
            ))}

            {data.grupos.map(grupo => (
                <Marker key={grupo.id} position={[grupo.latitude, grupo.longitude]} icon={BlueIcon}>
                    <Popup>
                        <strong>🤝 {grupo.nombre_grupo}</strong><br/>
                        Personas: {grupo.cantidad_personas}<br/>
                        Contacto: {grupo.contacto}
                    </Popup>
                </Marker>
            ))}
        </MapContainer>
    );
};

export default MapComponent;
