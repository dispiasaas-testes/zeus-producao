import React, { useState, useEffect } from 'react';
import axios from 'axios';

const AdminDashboard = () => {
  const [instances, setInstances] = useState([]);
  const [showKeys, setShowKeys] = useState({});
  const [apiKey, setApiKey] = useState(localStorage.getItem('master_key') || '');
  const [isAuthenticated, setIsAuthenticated] = useState(!!localStorage.getItem('master_key'));

  const handleLogin = () => {
    localStorage.setItem('master_key', apiKey);
    setIsAuthenticated(true);
  };

  useEffect(() => {
    if (isAuthenticated) fetchInstances();
  }, [isAuthenticated]);

  const fetchInstances = async () => {
    try {
      const { data } = await axios.get('http://localhost:3000/api/v1/sessions', {
        headers: { Authorization: `Bearer ${apiKey}` }
      });
      setInstances(data);
    } catch (err) { alert('Erro ao buscar instâncias.'); }
  };

  // Função para deletar instância
  const handleDelete = async (id) => {
    if (!window.confirm('Tem certeza que deseja deletar esta instância?')) return;
    try {
      await axios.delete(`http://localhost:3000/api/v1/sessions/${id}`, {
        headers: { Authorization: `Bearer ${apiKey}` }
      });
      fetchInstances(); // Atualiza a lista
    } catch (err) { alert('Erro ao deletar.'); }
  };

  // Função para suspender/desconectar
  const handleToggleStatus = async (id, currentStatus) => {
    try {
      const endpoint = currentStatus === 'CONNECTED' ? 'disconnect' : 'connect';
      await axios.post(`http://localhost:3000/api/v1/sessions/${id}/${endpoint}`, {}, {
        headers: { Authorization: `Bearer ${apiKey}` }
      });
      fetchInstances();
    } catch (err) { alert('Erro ao alterar status.'); }
  };

  if (!isAuthenticated) {
    return (
      <div style={{ padding: '50px' }}>
        <h1>Acesso Administrativo</h1>
        <input type="password" value={apiKey} onChange={(e) => setApiKey(e.target.value)} style={{ padding: '10px' }} />
        <button onClick={handleLogin}>Entrar</button>
      </div>
    );
  }

  return (
    <div style={{ padding: '40px' }}>
      <style>{`
        .card { background: #1e293b; color: white; padding: 20px; border-radius: 12px; margin-bottom: 15px; }
        .btn-danger { background: #ef4444; color: white; border: none; padding: 5px 10px; cursor: pointer; margin-right: 10px; }
        .btn-action { background: #38bdf8; color: #000; border: none; padding: 5px 10px; cursor: pointer; }
      `}</style>

      <h1>Gestão de Instâncias</h1>
      {instances.map(inst => (
        <div key={inst.id} className="card">
          <h2>{inst.id}</h2>
          <p>Status: {inst.status}</p>
          <button className="btn-danger" onClick={() => handleDelete(inst.id)}>Deletar</button>
          <button className="btn-action" onClick={() => handleToggleStatus(inst.id, inst.status)}>
            {inst.status === 'CONNECTED' ? 'Desconectar' : 'Conectar'}
          </button>
        </div>
      ))}
    </div>
  );
};

export default AdminDashboard;