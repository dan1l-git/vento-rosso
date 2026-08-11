import { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { apiFetch } from '../utils/apiFetch';
import { RedWindOverlay } from '../components/RedWindOverlay';

// Типізація даних про ціну з нашого бекенду
interface PricingBreakdown {
  base_price: number;
  trim_cost: number;
  options_total: number;
  total_price: number;
  options_breakdown: { id: number; name: string; price: number }[];
}

// Конфігурація, передана з Configurator через navigate(..., { state })
interface OrderPayload {
  car_id: number;
  trim_id: number;
  selected_options: number[];
  car_label: string;
  trim_label: string;
}

export const Checkout = () => {
  const navigate = useNavigate();
  const location = useLocation();

  // Реальна конфігурація приходить з Configurator; без неї чекаут не має сенсу
  const orderPayload = location.state as OrderPayload | null;

  const [pricing, setPricing] = useState<PricingBreakdown | null>(null);
  const [isLoadingPrice, setIsLoadingPrice] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [orderSuccess, setOrderSuccess] = useState(false);

  // Стан форми клієнта
  const [formData, setFormData] = useState({
    first_name: '',
    last_name: '',
    email: '',
    phone: ''
  });

  // Без конфігурації з Configurator тут нічого показувати — повертаємо користувача туди
  useEffect(() => {
    if (!orderPayload) {
      navigate('/configurator', { replace: true });
    }
  }, [orderPayload, navigate]);

  // Checkout сидить за ProtectedRoute, тому користувач тут точно залогінений —
  // підтягуємо його власний профіль і префілимо форму тим, що є в БД. Полів,
  // яких нема (null), лишаємо порожніми — клієнт заповнює їх сам.
  useEffect(() => {
    const loadProfile = async () => {
      try {
        const response = await apiFetch('/api/users/me');
        if (response.ok) {
          const data = await response.json();
          setFormData((prev) => ({
            ...prev,
            first_name: data.first_name ?? '',
            last_name: data.last_name ?? '',
            email: data.email ?? '',
            phone: data.phone ?? '',
          }));
        }
      } catch (error) {
        console.error('Failed to load profile for checkout prefill', error);
      }
    };
    loadProfile();
  }, []);

  // Завантаження розбивки ціни з бекенду при відкритті сторінки
  useEffect(() => {
    if (!orderPayload) return;

    const fetchPricing = async () => {
      try {
        const response = await apiFetch('/api/configurator/validate', {
            method: 'POST',
            body: {
              car_id: orderPayload.car_id,
              trim_id: orderPayload.trim_id,
              selected_options: orderPayload.selected_options
            }
        });

        const data = await response.json();
        if (response.ok && data.pricing) {
          setPricing(data.pricing);
        }
      } catch (error) {
        console.error("Failed to fetch price breakdown", error);
      } finally {
        setIsLoadingPrice(false);
      }
    };

    fetchPricing();
  }, [orderPayload]);

  if (!orderPayload) {
    return null;
  }

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmitOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);

    const fullOrderData = {
      car_id: orderPayload.car_id,
      trim_id: orderPayload.trim_id,
      selected_options: orderPayload.selected_options,
      customer: formData
    };

    try {
      const response = await apiFetch('/api/orders', {
            method: 'POST',
            body: fullOrderData
      });

      if (response.ok) {
        setOrderSuccess(true);
        setTimeout(() => navigate('/cabinet'), 3000); // Редирект в кабінет
      } else {
        console.error("Failed to submit order");
      }
    } catch (error) {
      console.error("Network error during submission", error);
    }
  };

  if (orderSuccess) {
    return (
      <div className="min-h-[60vh] flex flex-col items-center justify-center">
        <div className="bg-green-100 text-green-800 p-8 rounded-xl shadow-sm text-center max-w-md">
          <svg className="w-20 h-20 mx-auto mb-6 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>
          <h2 className="text-3xl font-bold mb-4">Order Confirmed!</h2>
          <p className="text-lg">Thank you, {formData.first_name}. Your vehicle is now entering the production queue.</p>
          <p className="mt-4 text-sm text-green-700">Redirecting to your cabinet...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto">
      <button
        onClick={() => navigate(`/configurator/${orderPayload.car_id}`)}
        className="flex items-center gap-1.5 text-sm font-semibold text-gray-500 hover:text-red-600 transition-colors mb-6"
      >
        ← Back to Configurator
      </button>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-10">

      {/* Ліва колонка: Форма клієнта */}
      <div className="bg-white p-8 rounded-xl shadow-sm border border-gray-200">
        <h2 className="text-2xl font-bold mb-6 border-b pb-4">Customer Information</h2>

        <div className="mb-6 p-3 bg-blue-50 border border-blue-200 text-blue-800 text-sm rounded-lg">
          Дані для замовлення заповнені автоматично, будь ласка перевірте правильність.
        </div>

        <form onSubmit={handleSubmitOrder} className="space-y-6">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">First Name</label>
              <input required type="text" name="first_name" value={formData.first_name} onChange={handleInputChange} className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 outline-none" placeholder="Enzo" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Last Name</label>
              <input required type="text" name="last_name" value={formData.last_name} onChange={handleInputChange} className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 outline-none" placeholder="Ferrari" />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Email Address</label>
            <input required type="email" name="email" value={formData.email} onChange={handleInputChange} className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 outline-none" placeholder="enzo@example.com" />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Phone Number</label>
            <input required type="tel" name="phone" value={formData.phone} onChange={handleInputChange} className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 outline-none" placeholder="+1 (555) 000-0000" />
          </div>

          <button
            type="submit"
            disabled={isSubmitting || isLoadingPrice}
            className="w-full bg-red-600 hover:bg-red-700 text-white font-bold py-4 rounded-lg transition-colors disabled:bg-gray-400 mt-8"
          >
            {isSubmitting ? 'Processing...' : 'Confirm Order'}
          </button>
        </form>
      </div>

      {/* Права колонка: Деталі замовлення (Order Summary) */}
      <div className="group relative overflow-hidden bg-[linear-gradient(160deg,var(--tw-gradient-stops))] from-zinc-900 via-zinc-900 to-red-900 text-white p-8 rounded-xl shadow-sm">
        <RedWindOverlay />
        <div className="relative z-10">
          <h2 className="text-2xl font-bold mb-6 border-b border-zinc-700 pb-4">Order Summary</h2>

          {isLoadingPrice ? (
            <div className="animate-pulse space-y-4">
              <div className="h-4 bg-zinc-700 rounded w-3/4"></div>
              <div className="h-4 bg-zinc-700 rounded w-1/2"></div>
              <div className="h-4 bg-zinc-700 rounded w-full"></div>
            </div>
          ) : pricing ? (
            <div className="space-y-6">

              <div className="flex justify-between items-center text-lg">
                <span className="text-zinc-400">{orderPayload.car_label}</span>
                <span className="font-semibold">${pricing.base_price.toLocaleString()}</span>
              </div>

              <div className="flex justify-between items-center text-lg">
                <span className="text-zinc-400">{orderPayload.trim_label}</span>
                <span className="font-semibold">+${pricing.trim_cost.toLocaleString()}</span>
              </div>

              <div className="border-t border-zinc-700 pt-4">
                <h4 className="text-sm uppercase tracking-wider text-zinc-500 mb-3">Configured Options</h4>
                {pricing.options_breakdown.map(opt => (
                  <div key={opt.id} className="flex justify-between items-center mb-2 text-sm">
                    <span className="text-zinc-300">• {opt.name}</span>
                    <span>{opt.price > 0 ? `+$${opt.price.toLocaleString()}` : 'Included'}</span>
                  </div>
                ))}
              </div>

              <div className="border-t border-zinc-700 pt-6 mt-6 flex justify-between items-center">
                <span className="text-xl text-zinc-400">Total Price</span>
                <span className="text-4xl font-bold text-red-500">${pricing.total_price.toLocaleString()}</span>
              </div>

            </div>
          ) : (
            <p className="text-red-400">Error loading price breakdown. Please return to configurator.</p>
          )}
        </div>
      </div>

      </div>
    </div>
  );
};