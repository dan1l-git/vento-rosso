import { useState, useEffect, useContext } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiFetch } from '../utils/apiFetch';
import { AuthContext } from '../context/AuthContext';

interface AdminSummary {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  phone: string | null;
}

export const AdminManagementList = () => {
  const navigate = useNavigate();
  const { user } = useContext(AuthContext);
  const [admins, setAdmins] = useState<AdminSummary[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchAdmins = async () => {
      try {
        const res = await apiFetch('/api/users/admins');
        if (res.ok) {
          const data = await res.json();
          setAdmins(data);
        }
      } catch (error) {
        console.error('Failed to fetch admins', error);
      } finally {
        setLoading(false);
      }
    };
    fetchAdmins();
  }, []);

  if (loading) return <div className="text-center py-20 text-gray-500 text-xl font-bold">Loading admins...</div>;

  return (
    <div className="bg-white p-8 rounded-xl shadow-lg border border-gray-100">

      <div className="flex justify-between items-end mb-8">
        <div>
          <h1 className="text-3xl font-bold text-zinc-900 mb-2">Manage Admins</h1>
          <p className="text-gray-500">Create and edit administrator accounts.</p>
        </div>
        <button
          onClick={() => navigate('/admin/users/new')}
          className="bg-red-600 hover:bg-red-700 text-white font-bold px-6 py-3 rounded-lg transition-colors"
        >
          + Create Admin
        </button>
      </div>

      {admins.length === 0 ? (
        <div className="p-16 text-center text-gray-500 font-medium border border-dashed border-gray-300 rounded-lg">
          No admins yet. Click "Create Admin" to add the first one.
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {admins.map((admin) => (
            <button
              key={admin.id}
              onClick={() => navigate(`/admin/users/${admin.id}`)}
              className="relative text-left bg-gray-50 border border-gray-200 rounded-xl p-5 hover:border-red-500 hover:shadow-md transition-all"
            >
              {admin.id === user?.id && (
                <span className="absolute top-3 right-3 bg-zinc-900 text-white text-xs font-bold uppercase tracking-wide px-2 py-1 rounded">
                  You
                </span>
              )}
              <div className="w-12 h-12 rounded-full bg-red-100 text-red-600 flex items-center justify-center font-bold text-lg mb-3">
                {admin.first_name?.[0]?.toUpperCase() ?? admin.email[0].toUpperCase()}
              </div>
              <h3 className="font-bold text-zinc-900 truncate">{admin.first_name} {admin.last_name}</h3>
              <p className="text-sm text-gray-500 truncate">{admin.email}</p>
              {admin.phone && <p className="text-xs text-gray-400 mt-1">{admin.phone}</p>}
            </button>
          ))}
        </div>
      )}
    </div>
  );
};
