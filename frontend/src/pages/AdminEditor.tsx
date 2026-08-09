import { useState, useEffect, useContext } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { apiFetch } from '../utils/apiFetch';
import { AuthContext } from '../context/AuthContext';

interface AdminDetails {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  phone: string | null;
}

export const AdminEditor = ({ mode }: { mode: 'create' | 'edit' }) => {
  const navigate = useNavigate();
  const { userId: userIdParam } = useParams();
  const { user: currentUser } = useContext(AuthContext);

  const [loadingAdmin, setLoadingAdmin] = useState(mode === 'edit');
  const [saving, setSaving] = useState(false);

  const [email, setEmail] = useState('');
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');

  const isOwnAccount = mode === 'edit' && Number(userIdParam) === currentUser?.id;

  useEffect(() => {
    if (mode !== 'edit' || !userIdParam) return;
    const load = async () => {
      setLoadingAdmin(true);
      try {
        const res = await apiFetch(`/api/users/admins/${userIdParam}`);
        if (!res.ok) {
          alert('Admin not found');
          navigate('/admin/users');
          return;
        }
        const data: AdminDetails = await res.json();
        setEmail(data.email);
        setFirstName(data.first_name);
        setLastName(data.last_name);
        setPhone(data.phone ?? '');
      } catch (error) {
        console.error('Failed to load admin', error);
      } finally {
        setLoadingAdmin(false);
      }
    };
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode, userIdParam]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !firstName || !lastName || !password) return;
    setSaving(true);
    try {
      const res = await apiFetch('/api/users/', {
        method: 'POST',
        body: {
          email, password, role: 'ADMIN',
          first_name: firstName, last_name: lastName,
          phone: phone || null,
        },
      });
      if (res.ok) {
        navigate('/admin/users');
      } else {
        const data = await res.json().catch(() => null);
        alert(data?.error ?? 'Failed to create admin');
      }
    } finally {
      setSaving(false);
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!userIdParam) return;
    setSaving(true);
    try {
      const body: Record<string, unknown> = { email, first_name: firstName, last_name: lastName, phone };
      if (password) body.password = password;

      const res = await apiFetch(`/api/users/${userIdParam}`, { method: 'PATCH', body });
      if (res.ok) {
        setPassword('');
      } else {
        const data = await res.json().catch(() => null);
        alert(data?.error ?? 'Failed to save changes');
      }
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!userIdParam) return;
    if (!window.confirm(`Permanently delete admin "${firstName} ${lastName}" (${email})? This cannot be undone.`)) return;

    const res = await apiFetch(`/api/users/${userIdParam}`, { method: 'DELETE' });
    if (res.ok) {
      navigate('/admin/users');
    } else {
      const data = await res.json().catch(() => null);
      alert(data?.error ?? 'Failed to delete admin');
    }
  };

  if (loadingAdmin) {
    return <div className="text-center py-20 text-gray-500 text-xl font-bold">Loading admin...</div>;
  }

  return (
    <div className="bg-white p-8 rounded-xl shadow-lg border border-gray-100">

      <button
        onClick={() => navigate('/admin/users')}
        className="flex items-center gap-1.5 text-sm font-semibold text-gray-500 hover:text-red-600 transition-colors mb-6"
      >
        ← Back to Manage Admins
      </button>

      <div className="flex justify-between items-start mb-8">
        <div>
          <h1 className="text-3xl font-bold text-zinc-900 mb-2">
            {mode === 'create' ? 'Create Admin' : `Edit: ${firstName} ${lastName}`}
          </h1>
          <p className="text-gray-500">Administrator account details and access.</p>
        </div>
        {mode === 'edit' && !isOwnAccount && (
          <button
            onClick={handleDelete}
            className="text-sm font-bold px-4 py-2 rounded-lg border border-red-300 text-red-600 hover:bg-red-50 transition-colors"
          >
            Delete Admin
          </button>
        )}
      </div>

      <form onSubmit={mode === 'create' ? handleCreate : handleSave} className="max-w-lg space-y-4">
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">First Name</label>
            <input required value={firstName} onChange={(e) => setFirstName(e.target.value)}
                   className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 outline-none" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Last Name</label>
            <input required value={lastName} onChange={(e) => setLastName(e.target.value)}
                   className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 outline-none" />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
          <input required type="email" value={email} onChange={(e) => setEmail(e.target.value)}
                 className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 outline-none" />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Phone (optional)</label>
          <input value={phone} onChange={(e) => setPhone(e.target.value)}
                 className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 outline-none" />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            {mode === 'create' ? 'Password' : 'New Password (optional)'}
          </label>
          <input
            required={mode === 'create'}
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder={mode === 'edit' ? 'Leave blank to keep current password' : ''}
            className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 outline-none"
          />
        </div>

        <button type="submit" disabled={saving}
                className="bg-red-600 hover:bg-red-700 text-white font-bold px-6 py-3 rounded-lg transition-colors disabled:bg-gray-400">
          {mode === 'create' ? (saving ? 'Creating...' : 'Create Admin') : (saving ? 'Saving...' : 'Save Changes')}
        </button>
      </form>
    </div>
  );
};
