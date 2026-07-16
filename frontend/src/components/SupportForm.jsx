import React, { useState } from 'react';
import axios from 'axios';

const SupportForm = () => {
    const [formData, setFormData] = useState({
        nombre_grupo: '',
        cantidad_personas: '',
        contacto: '',
        latitude: '',
        longitude: ''
    });

    const handleSubmit = async (e) => {
        e.preventDefault();
        try {
            await axios.post('/api/grupos-apoyo/', formData);
            alert("Registro enviado con éxito");
            setFormData({ nombre_grupo: '', cantidad_personas: '', contacto: '', latitude: '', longitude: '' });
        } catch (err) {
            alert("Error al enviar el formulario");
        }
    };

    return (
        <div className="side-panel">
            <h2>Registrar Grupo de Apoyo</h2>
            <form onSubmit={handleSubmit}>
                <input type="text" placeholder="Nombre del Grupo" value={formData.nombre_grupo} 
                       onChange={e => setFormData({...formData, nombre_grupo: e.target.value})} required />
                <input type="number" placeholder="Cantidad Personas" value={formData.cantidad_personas} 
                       onChange={e => setFormData({...formData, cantidad_personas: e.target.value})} required />
                <input type="text" placeholder="Contacto (Tlf/User)" value={formData.contacto} 
                       onChange={e => setFormData({...formData, contacto: e.target.value})} required />
                <div className="coords">
                    <input type="text" placeholder="Latitud" value={formData.latitude} 
                           onChange={e => setFormData({...formData, latitude: e.target.value})} required />
                    <input type="text" placeholder="Longitud" value={formData.longitude} 
                           onChange={e => setFormData({...formData, longitude: e.target.value})} required />
                </div>
                <button type="submit">Registrar Apoyo</button>
            </form>
        </div>
    );
};

export default SupportForm;
