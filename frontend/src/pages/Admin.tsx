import { useState, useEffect, useContext } from 'react';
import { AuthContext } from '../context/AuthContext';

interface OrderData {
  id: number;
  user_email: string;
  car_name: string;
  options: string[];
  total_price: number;
  status: string;
  created_at: string;
}

const STATUSES = ['PENDING', 'IN_PRODUCTION', 'READY', 'COMPLETED', 'CANCELLED'];

export const Admin = () => {
  const { token } = useContext(AuthContext);
  const [orders, setOrders] = useState<OrderData[]>([]);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [sortBy, setSortBy] = useState<'date' | 'price'>('date');
  const [loading, setLoading] = useState(true);

  // Отримання всіх замовлень
  useEffect(() => {
    const fetchOrders = async () => {
      try {
        const res = await fetch('/api/admin/orders', {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (res.ok) {
          const data = await res.json();
          setOrders(data);
        }
      } catch (error) {
        console.error("Failed to fetch admin orders", error);
      } finally {
        setLoading(false);
      }
    };
    fetchOrders();
  }, [token]);

  // Зміна статусу
  const handleStatusChange = async (orderId: number, newStatus: string) => {
    const originalOrders = [...orders];
    setOrders(orders.map(o => o.id === orderId ? { ...o, status: newStatus } : o));

    try {
      const res = await fetch(`/api/admin/orders/${orderId}/status`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ status: newStatus })
      });

      if (!res.ok) throw new Error("Failed to update status");
    } catch (error) {
      console.error(error);
      setOrders(originalOrders);
      alert('Failed to update status on the server. Change reverted.');
    }
  };

  // Фільтрація та сортування
  const processedOrders = orders
    .filter(o => statusFilter === 'ALL' || o.status === statusFilter)
    .filter(o =>
      o.user_email.toLowerCase().includes(search.toLowerCase()) ||
      o.car_name.toLowerCase().includes(search.toLowerCase()) ||
      o.id.toString().includes(search)
    )
    .sort((a, b) => {
      if (sortBy === 'price') return b.total_price - a.total_price;
      return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
    });

  if (loading) return <div className="text-center py-20 text-gray-500 text-xl font-bold">Loading CRM Data...</div>;

  return (
    <div className="bg-white p-8 rounded-xl shadow-lg border border-gray-100">

      {/* Header */}
      <div className="flex justify-between items-end mb-8">
        <div>
          <h1 className="text-3xl font-bold text-zinc-900 mb-2">Order Management Center</h1>
          <p className="text-gray-500">Monitor and update customer configurations in real-time.</p>
        </div>
        <div className="text-sm font-bold text-gray-400">Total: {processedOrders.length} orders</div>
      </div>

      {/* Control Panel */}
      <div className="flex gap-4 mb-6 p-4 bg-gray-50 rounded-lg border border-gray-200">
        <input
          type="text"
          placeholder="Search by ID, Email or Car..."
          className="flex-1 p-2.5 rounded-md border border-gray-300 focus:border-red-500 focus:ring-1 focus:ring-red-500 outline-none"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />

        <select
          className="p-2.5 rounded-md border border-gray-300 outline-none cursor-pointer bg-white"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
        >
          <option value="ALL">All Statuses</option>
          {STATUSES.map(s => <option key={s} value={s}>{s}</option>)}
        </select>

        <select
          className="p-2.5 rounded-md border border-gray-300 outline-none cursor-pointer bg-white"
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value as 'date' | 'price')}
        >
          <option value="date">Sort by Date (Newest)</option>
          <option value="price">Sort by Price (Highest)</option>
        </select>
      </div>

      {/* CRM Table */}
      <div className="overflow-x-auto rounded-lg border border-gray-200">
        <table className="w-full text-left text-sm">
          <thead className="bg-zinc-900 text-white whitespace-nowrap">
            <tr>
              <th className="p-4 font-semibold tracking-wider">ID / Date</th>
              <th className="p-4 font-semibold tracking-wider">Client Email</th>
              <th className="p-4 font-semibold tracking-wider w-1/3">Configuration</th>
              <th className="p-4 font-semibold tracking-wider">Total Price</th>
              <th className="p-4 font-semibold tracking-wider">Status Control</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200">
            {processedOrders.length > 0 ? (
              processedOrders.map(order => (
                <tr key={order.id} className="hover:bg-red-50 transition-colors align-top">
                  <td className="p-4 whitespace-nowrap">
                    <div className="font-bold text-gray-900">#{order.id}</div>
                    <div className="text-xs text-gray-500 mt-1">{order.created_at}</div>
                  </td>
                  <td className="p-4 font-medium text-gray-800 break-all">{order.user_email}</td>
                  <td className="p-4">
                    <div className="font-bold text-zinc-900 mb-2">{order.car_name}</div>

                    {/* Рендер опцій у вигляді тегів */}
                    {order.options && order.options.length > 0 ? (
                      <div className="flex flex-wrap gap-1.5">
                        {order.options.map((opt, idx) => (
                          <span
                            key={idx}
                            className="px-2 py-1 bg-gray-100 text-gray-600 text-[11px] rounded border border-gray-200"
                          >
                            {opt}
                          </span>
                        ))}
                      </div>
                    ) : (
                      <span className="text-xs text-gray-400 italic">Base Configuration (No extra options)</span>
                    )}
                  </td>
                  <td className="p-4 font-bold text-zinc-900 whitespace-nowrap">
                    ${order.total_price.toLocaleString()}
                  </td>
                  <td className="p-4 whitespace-nowrap">
                    <select
                      className={`p-2 rounded-md font-bold text-xs uppercase cursor-pointer border outline-none w-full
                        ${order.status === 'READY' || order.status === 'DELIVERED' ? 'bg-green-100 text-green-800 border-green-300' : 
                          order.status === 'PENDING' ? 'bg-yellow-100 text-yellow-800 border-yellow-300' : 
                          order.status === 'CANCELLED' ? 'bg-red-100 text-red-800 border-red-300' :
                          'bg-blue-100 text-blue-800 border-blue-300'}`}
                      value={order.status}
                      onChange={(e) => handleStatusChange(order.id, e.target.value)}
                    >
                      {STATUSES.map(s => <option key={s} value={s}>{s}</option>)}
                    </select>
                  </td>
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan={5} className="p-10 text-center text-gray-500 font-medium">
                  No orders found matching your criteria.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

    </div>
  );
};