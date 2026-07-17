import { useState, useEffect } from 'react';
import { io, Socket } from 'socket.io-client';

// Інтерфейс для замовлення
interface Order {
  id: number;
  car_name: string;
  total_price: number;
  status: 'PENDING' | 'IN_PRODUCTION' | 'READY' | 'COMPLETED' | 'CANCELLED';
  created_at: string;
}

const STATUS_STEPS = ['PENDING', 'IN_PRODUCTION', 'READY', 'COMPLETED'];

export const Cabinet = () => {
  const [orders, setOrders] = useState<Order[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchOrders = async () => {
      const token = localStorage.getItem('access_token');

      try {
        const response = await fetch('/api/orders', {
          headers: {
            'Authorization': `Bearer ${token}`
          }
        });

        if (response.ok) {
          const data = await response.json();
          setOrders(data);
        } else {
          console.error('Failed to fetch orders');
        }
      } catch (error) {
        console.error('Network error:', error);
      } finally {
        setIsLoading(false);
      }
    };

    fetchOrders();

    // Підключаємося до WebSockets (Vite proxy перенаправить це на 5001 порт)
    const socket: Socket = io('http://127.0.0.1:5001', {
      auth: { token: localStorage.getItem('access_token') },
      autoConnect: true,
    });

    socket.on('connect', () => {
      console.log('✅ Connected to WebSocket server!');
    });

    // Слухач події, яку відправить бекенд
    socket.on('order_status_update', (data: { order_id: number; new_status: Order['status'] }) => {
      console.log('🔔 Status update received:', data);
      setOrders((prevOrders) =>
        prevOrders.map((order) =>
          order.id === data.order_id ? { ...order, status: data.new_status } : order
        )
      );
    });

    return () => {
      socket.disconnect();
    };
  }, []);

  // Допоміжна функція для визначення ширини прогрес-бару
  const getProgressWidth = (status: string) => {
    const index = STATUS_STEPS.indexOf(status);
    if (index === -1) return '0%'; // Для CANCELLED
    if (index === 0) return '10%';
    return `${(index / (STATUS_STEPS.length - 1)) * 100}%`;
  };

  return (
    <div className="max-w-4xl mx-auto py-8">
      <h1 className="text-3xl font-bold mb-8 text-gray-900">My Orders</h1>

      {isLoading ? (
        <div className="text-center py-12 text-gray-500">Loading your garage...</div>
      ) : orders.length === 0 ? (
        <div className="text-center py-12 bg-gray-50 rounded-lg border border-gray-200">
          <p className="text-gray-500 mb-4">You don't have any active orders.</p>
        </div>
      ) : (
        <div className="space-y-6">
          {orders.map((order) => (
            <div key={order.id} className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 overflow-hidden">
              <div className="flex justify-between items-start mb-6">
                <div>
                  <h3 className="text-xl font-bold text-gray-900">Order #{order.id}</h3>
                  <p className="text-gray-500">{order.car_name}</p>
                </div>
                <div className="text-right">
                  <p className="text-2xl font-bold text-gray-900">${order.total_price.toLocaleString()}</p>
                  <p className="text-sm text-gray-500">{order.created_at}</p>
                </div>
              </div>

              {/* Progress Timeline */}
              {order.status === 'CANCELLED' ? (
                <div className="bg-red-50 text-red-600 p-4 rounded-lg font-bold text-center">
                  ORDER CANCELLED
                </div>
              ) : (
                <div className="relative pt-8 pb-2">
                  <div className="overflow-hidden h-2 mb-4 text-xs flex rounded bg-gray-200">
                    <div
                      style={{ width: getProgressWidth(order.status) }}
                      className="shadow-none flex flex-col text-center whitespace-nowrap text-white justify-center bg-red-600 transition-all duration-1000 ease-in-out"
                    ></div>
                  </div>
                  <div className="flex justify-between text-xs font-semibold text-gray-500 uppercase tracking-wider">
                    <span className={STATUS_STEPS.indexOf(order.status) >= 0 ? 'text-gray-900' : ''}>Pending</span>
                    <span className={STATUS_STEPS.indexOf(order.status) >= 1 ? 'text-gray-900' : ''}>In Production</span>
                    <span className={STATUS_STEPS.indexOf(order.status) >= 2 ? 'text-gray-900' : ''}>Ready</span>
                    <span className={STATUS_STEPS.indexOf(order.status) >= 3 ? 'text-green-600 font-bold' : ''}>Completed</span>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};