import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiFetch } from '../utils/apiFetch';

interface CarSummary {
  id: number;
  brand: string;
  model_name: string;
  base_price: number;
  is_active: boolean;
  cover_image_id: number | null;
}

export const CarManagementList = () => {
  const navigate = useNavigate();
  const [cars, setCars] = useState<CarSummary[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchCars = async () => {
      try {
        const res = await apiFetch('/api/cars/admin/all');
        if (res.ok) {
          const data = await res.json();
          setCars(data);
        }
      } catch (error) {
        console.error('Failed to fetch cars', error);
      } finally {
        setLoading(false);
      }
    };
    fetchCars();
  }, []);

  if (loading) return <div className="text-center py-20 text-gray-500 text-xl font-bold">Loading cars...</div>;

  return (
    <div className="bg-white p-8 rounded-xl shadow-lg border border-gray-100">

      <div className="flex justify-between items-end mb-8">
        <div>
          <h1 className="text-3xl font-bold text-zinc-900 mb-2">Car Management</h1>
          <p className="text-gray-500">Create and edit cars, trims, options and photo galleries.</p>
        </div>
        <button
          onClick={() => navigate('/admin/cars/new')}
          className="bg-red-600 hover:bg-red-700 text-white font-bold px-6 py-3 rounded-lg transition-colors"
        >
          + Create Car
        </button>
      </div>

      {cars.length === 0 ? (
        <div className="p-16 text-center text-gray-500 font-medium border border-dashed border-gray-300 rounded-lg">
          No cars yet. Click "Create Car" to add the first one.
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {cars.map((car) => (
            <button
              key={car.id}
              onClick={() => navigate(`/admin/cars/${car.id}`)}
              className="relative text-left bg-gray-50 border border-gray-200 rounded-xl overflow-hidden hover:border-red-500 hover:shadow-md transition-all"
            >
              {!car.is_active && (
                <span className="absolute top-3 left-3 z-10 bg-yellow-400 text-yellow-900 text-xs font-bold uppercase tracking-wide px-2 py-1 rounded">
                  Draft
                </span>
              )}

              <div className="aspect-video bg-gray-200 flex items-center justify-center overflow-hidden">
                {car.cover_image_id ? (
                  <img
                    src={`/api/cars/images/${car.cover_image_id}`}
                    alt={`${car.brand} ${car.model_name}`}
                    className="w-full h-full object-cover"
                  />
                ) : (
                  <span className="text-gray-400 text-sm font-medium">No photo yet</span>
                )}
              </div>

              <div className="p-4">
                <h3 className="font-bold text-zinc-900 truncate">{car.brand} {car.model_name}</h3>
                <p className="text-sm text-gray-500">${car.base_price.toLocaleString()}</p>
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
};
