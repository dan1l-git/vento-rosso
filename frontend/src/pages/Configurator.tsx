import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';

type Tab = 'model' | 'trim' | 'paint' | 'options';

// Інтерфейс для відповіді від PriceCalculator
interface PricingData {
  base_price: number;
  trim_cost: number;
  options_total: number;
  total_price: number;
}

export const Configurator = () => {
    const navigate = useNavigate();
    const [activeTab, setActiveTab] = useState<Tab>('model');

  // Стан працює з ID для інтеграції з бекендом
  const [selections, setSelections] = useState({
    car_id: 1, // Vento R1
    trim_id: 1, // Sport
    paint_id: 10, // Rosso Corsa (ID опції кольору)
    selected_options: [] as number[], // Масив вибраних додаткових опцій
  });

  const [validationErrors, setValidationErrors] = useState<string[]>([]);
  const [pricing, setPricing] = useState<PricingData | null>(null);
  const [isValidating, setIsValidating] = useState(false);

  // Імітація доступних опцій (В реальності це прийде з GET /cars/<id>)
  const availableOptions = [
    { id: 20, name: 'Carbon Fiber Spoiler', price: 1500, requires: [] },
    { id: 21, name: 'Panoramic Roof', price: 2000, excludes: [20] }, // Несумісно зі спойлером
    { id: 22, name: 'Track Telemetry', price: 800, requires: [20] }, // Вимагає спойлер
  ];

  // Виклик API Rule Engine при кожній зміні конфігурації
  useEffect(() => {
    const validateConfiguration = async () => {
      setIsValidating(true);
      setValidationErrors([]);

      try {
        // Відправка даних на бекенд ендпоінт валідації
        const response = await fetch('/api/configurator/validate', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            car_id: selections.car_id,
            trim_id: selections.trim_id,
            selected_options: [selections.paint_id, ...selections.selected_options]
          })
        });

        const data = await response.json();

        if (!response.ok) {
          // Якщо бекенд повертає статус 400, відображаємо помилки
          if (data.errors) {
            setValidationErrors(data.errors);
          }
        } else {
          // Якщо статус 200, зберігаємо прораховану ціну
          if (data.pricing) {
            setPricing(data.pricing);
          }
        }
      } catch (error) {
        console.error("Failed to validate configuration", error);
      } finally {
        setIsValidating(false);
      }
    };

    // Оскільки ми зараз без піднятого Flask, закоментуємо реальний fetch
    // і додамо клієнтську імітацію для візуалізації логіки бекенду.
    /* validateConfiguration(); */

    // --- ІМІТАЦІЯ БЕКЕНДУ ДЛЯ ПЕРЕВІРКИ UI ---
    setTimeout(() => {
      const mockErrors: string[] = [];
      const opts = selections.selected_options;

      if (opts.includes(20) && opts.includes(21)) {
        mockErrors.push("Конфлікт: Опція 'Carbon Fiber Spoiler' несумісна з 'Panoramic Roof'.");
      }
      if (opts.includes(22) && !opts.includes(20)) {
        mockErrors.push("Відсутня залежність: 'Track Telemetry' вимагає обов'язкового додавання 'Carbon Fiber Spoiler'.");
      }

      if (mockErrors.length > 0) {
        setValidationErrors(mockErrors);
        setPricing(null);
      } else {
        setValidationErrors([]);
        setPricing({
          base_price: 45000,
          trim_cost: 5000,
          options_total: opts.reduce((acc, curr) => acc + (availableOptions.find(o => o.id === curr)?.price || 0), 0),
          total_price: 50000 + opts.reduce((acc, curr) => acc + (availableOptions.find(o => o.id === curr)?.price || 0), 0)
        });
      }
    }, 300);
    // ------------------------------------------

  }, [selections]);

  const toggleOption = (optionId: number) => {
    setSelections(prev => {
      const isSelected = prev.selected_options.includes(optionId);
      return {
        ...prev,
        selected_options: isSelected
          ? prev.selected_options.filter(id => id !== optionId)
          : [...prev.selected_options, optionId]
      };
    });
  };

  const handleColorChange = (optionId: number) => {
    setSelections({ ...selections, paint_id: optionId });
  };

  return (
    <div className="flex flex-col lg:flex-row gap-6 h-[calc(100vh-140px)]">

      {/* Viewport */}
      <div className="lg:w-2/3 bg-white rounded-xl shadow-sm border border-gray-200 relative overflow-hidden flex items-center justify-center p-8">

        {/* Блокування Viewport під час валідації */}
        {isValidating && (
           <div className="absolute inset-0 bg-white/50 z-50 flex items-center justify-center backdrop-blur-sm">
             <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-red-600"></div>
           </div>
        )}

        {/* Warning Banner (відображається поверх авто) */}
        {validationErrors.length > 0 && (
          <div className="absolute top-4 left-4 right-4 z-50 bg-red-100 border-l-4 border-red-600 p-4 rounded shadow-md">
            <h3 className="text-red-800 font-bold mb-1">Configuration Conflict</h3>
            <ul className="list-disc pl-5 text-sm text-red-700">
              {validationErrors.map((err, idx) => (
                <li key={idx}>{err}</li>
              ))}
            </ul>
          </div>
        )}

        <div className="relative w-full max-w-2xl aspect-video bg-gray-100 rounded-lg overflow-hidden flex items-center justify-center shadow-inner">
          <div className="absolute inset-0 z-10 flex items-center justify-center text-gray-300 font-bold text-4xl">
            BASE CAR LAYER
          </div>
          <div
            className="absolute inset-0 z-20 opacity-40 mix-blend-multiply transition-colors duration-500 ease-in-out"
            style={{ backgroundColor: selections.paint_id === 10 ? '#dc3545' : selections.paint_id === 11 ? '#212529' : '#f8f9fa' }}
          ></div>
        </div>
      </div>

      {/* Controls */}
      <div className="lg:w-1/3 bg-white rounded-xl shadow-sm border border-gray-200 flex flex-col overflow-hidden">

        <div className="flex border-b border-gray-200 bg-gray-50">
          {(['model', 'trim', 'paint', 'options'] as Tab[]).map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`flex-1 py-4 text-sm font-semibold uppercase tracking-wider transition-colors ${
                activeTab === tab
                  ? 'border-b-2 border-red-600 text-red-600 bg-white'
                  : 'text-gray-500 hover:text-gray-900 hover:bg-gray-100'
              }`}
            >
              {tab}
            </button>
          ))}
        </div>

        <div className="p-6 flex-grow overflow-y-auto">
          {activeTab === 'options' && (
            <div>
              <h3 className="text-xl font-bold mb-4">Additional Options</h3>
              <div className="space-y-3">
                {availableOptions.map(opt => {
                  const isChecked = selections.selected_options.includes(opt.id);
                  // Визначаємо, чи заблокована опція через несумісність (EXCLUDES)
                  const isLockedByConflict = availableOptions.some(otherOpt =>
                    selections.selected_options.includes(otherOpt.id) && otherOpt.excludes?.includes(opt.id)
                  );

                  return (
                    <div
                      key={opt.id}
                      className={`p-4 border rounded-lg transition-colors flex items-center justify-between cursor-pointer ${
                        isChecked ? 'border-red-600 bg-red-50' : isLockedByConflict ? 'border-gray-200 bg-gray-100 opacity-60 cursor-not-allowed' : 'border-gray-200 hover:border-gray-300'
                      }`}
                      onClick={() => !isLockedByConflict && toggleOption(opt.id)}
                    >
                      <div>
                        <h4 className="font-bold text-gray-900">{opt.name}</h4>
                        {isLockedByConflict && (
                          <span className="text-xs text-red-600 font-semibold">Incompatible with current selection</span>
                        )}
                      </div>
                      <span className="text-gray-600">+${opt.price}</span>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {activeTab === 'paint' && (
            <div>
              <h3 className="text-xl font-bold mb-4">Exterior Color</h3>
              <div className="flex gap-4">
                {[
                  { id: 10, name: 'Rosso Corsa', hex: '#dc3545' },
                  { id: 11, name: 'Nero', hex: '#212529' },
                  { id: 12, name: 'Bianco', hex: '#f8f9fa' }
                ].map((color) => (
                  <button
                    key={color.id}
                    onClick={() => handleColorChange(color.id)}
                    title={color.name}
                    className={`w-12 h-12 rounded-full shadow-md border-2 transition-transform ${
                      selections.paint_id === color.id ? 'border-gray-900 scale-110' : 'border-gray-300 hover:scale-105'
                    }`}
                    style={{ backgroundColor: color.hex }}
                  />
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Підсумок */}
        <div className="p-6 bg-zinc-900 text-white mt-auto border-t border-zinc-800">
          <div className="flex justify-between items-center mb-4">
            <span className="text-gray-400">Total Price:</span>
            <span className="text-2xl font-bold">
              {pricing ? `$${pricing.total_price.toLocaleString()}` : 'Calculating...'}
            </span>
          </div>

          <button
            onClick={() => navigate('/checkout')}
            disabled={validationErrors.length > 0 || isValidating}
            className={`w-full font-bold py-3 rounded-lg transition-colors ${
              validationErrors.length > 0 
                ? 'bg-zinc-700 text-zinc-500 cursor-not-allowed' 
                : 'bg-red-600 hover:bg-red-700 text-white'
            }`}
          >
            {validationErrors.length > 0 ? 'Resolve Conflicts to Continue' : 'Proceed to Checkout'}
          </button>
        </div>

      </div>
    </div>
  );
};