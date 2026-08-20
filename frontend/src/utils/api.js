// src/utils/api.js
import axios from 'axios';

const api = axios.create({ baseURL: '/api' });

export const getPatients    = ()   => api.get('/patients');
export const addPatient     = (d)  => api.post('/patients/add', d);
export const getActivity    = (id) => api.get(`/activity/${id}`);
export const getAlerts      = (id) => api.get(`/alerts?patient_id=${id}`);
export const acknowledgeAlert = (id) => api.put(`/alerts/${id}/acknowledge`);
export const resolveAlert   = (id) => api.put(`/alerts/${id}/resolve`);

export default api;
