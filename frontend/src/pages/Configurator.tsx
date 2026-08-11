import { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { apiFetch } from '../utils/apiFetch';
import { RedWindOverlay } from '../components/RedWindOverlay';

type Tab = 'model' | 'trim' | 'paint' | 'options';

interface CarOption {
  id: number;
  category_id: number;
  name: string;
  price: number;
  is_default: boolean;
  hex_code: string | null;
  visual_asset_url: string | null;
}

interface CarTrim {
  id: number;
  name: string;
  additional_cost: number;
  options: CarOption[];
}

interface CarImageInfo {
  id: number;
  angle: string;
  trim_id: number | null;
  option_id: number | null;
}

interface CarDetails {
  id: number;
  brand: string;
  model_name: string;
  base_price: number;
  trims: CarTrim[];
  images: CarImageInfo[];
}

// Prev/next carousel over the photos matching the current trim+color
// selection. Remounted (via `key`) whenever that selection changes, so it
// always starts back at the first photo instead of an index that might be
// out of range for the new set.
const PhotoCarousel = ({ images, alt }: { images: number[]; alt: string }) => {
  const [index, setIndex] = useState(0);

  const goPrev = (e: React.MouseEvent) => {
    e.stopPropagation();
    setIndex((i) => (i - 1 + images.length) % images.length);
  };
  const goNext = (e: React.MouseEvent) => {
    e.stopPropagation();
    setIndex((i) => (i + 1) % images.length);
  };

  return (
    <div className="relative w-full h-full">
      <img src={`/api/cars/images/${images[index]}`} alt={alt} className="w-full h-full object-cover" />
      {images.length > 1 && (
        <>
          <button
            onClick={goPrev}
            aria-label="Previous photo"
            className="absolute left-3 top-1/2 -translate-y-1/2 w-10 h-10 rounded-full bg-black/50 hover:bg-black/70 text-white flex items-center justify-center text-xl transition-colors"
          >
            ‹
          </button>
          <button
            onClick={goNext}
            aria-label="Next photo"
            className="absolute right-3 top-1/2 -translate-y-1/2 w-10 h-10 rounded-full bg-black/50 hover:bg-black/70 text-white flex items-center justify-center text-xl transition-colors"
          >
            ›
          </button>
          <div className="absolute bottom-3 left-1/2 -translate-x-1/2 flex gap-1.5">
            {images.map((id, i) => (
              <span key={id} className={`w-1.5 h-1.5 rounded-full ${i === index ? 'bg-white' : 'bg-white/40'}`} />
            ))}
          </div>
        </>
      )}
    </div>
  );
};

// Інтерфейс для відповіді від PriceCalculator
interface PricingData {
  base_price: number;
  trim_cost: number;
  options_total: number;
  total_price: number;
}

export const Configurator = () => {
  const navigate = useNavigate();
  // The home page catalog links to /configurator/:carId; bare /configurator
  // (no param) still works — Checkout redirects there when its config state
  // is missing.
  const { carId } = useParams<{ carId: string }>();
  const CAR_ID = carId ? Number(carId) : 1;
  const [activeTab, setActiveTab] = useState<Tab>('model');

  const [car, setCar] = useState<CarDetails | null>(null);
  const [isLoadingCar, setIsLoadingCar] = useState(true);

  // Стан працює з ID для інтеграції з бекендом
  const [selections, setSelections] = useState({
    car_id: CAR_ID,
    trim_id: 0,
    paint_id: null as number | null,
    selected_options: [] as number[],
  });

  const [validationErrors, setValidationErrors] = useState<string[]>([]);
  const [pricing, setPricing] = useState<PricingData | null>(null);
  const [isValidating, setIsValidating] = useState(false);

  // Комплектація визначає, які опції (колір + додаткові) взагалі доступні —
  // тому дефолти перераховуються щоразу, коли обрана комплектація змінюється.
  const applyTrimDefaults = (trim: CarTrim) => {
    const defaultPaint = trim.options.find((o) => o.hex_code);
    const defaultOptionIds = trim.options.filter((o) => !o.hex_code && o.is_default).map((o) => o.id);

    setSelections({
      car_id: CAR_ID,
      trim_id: trim.id,
      paint_id: defaultPaint ? defaultPaint.id : null,
      selected_options: defaultOptionIds,
    });
  };

  // Завантаження реальних даних авто (бренд, комплектації, опції) з бекенду
  useEffect(() => {
    const loadCar = async () => {
      try {
        const response = await apiFetch(`/api/cars/${CAR_ID}`);
        if (response.ok) {
          const data: CarDetails = await response.json();
          setCar(data);

          const firstTrim = data.trims[0];
          if (firstTrim) {
            applyTrimDefaults(firstTrim);
          }
        }
      } catch (error) {
        console.error('Failed to load car details', error);
      } finally {
        setIsLoadingCar(false);
      }
    };

    loadCar();
  }, [CAR_ID]);

  const currentTrim = car?.trims.find((t) => t.id === selections.trim_id) ?? null;
  const paintOptions = currentTrim?.options.filter((o) => o.hex_code) ?? [];
  const additionalOptions = currentTrim?.options.filter((o) => !o.hex_code) ?? [];
  const selectedPaint = paintOptions.find((o) => o.id === selections.paint_id) ?? null;

  // A photo applies to the current selection if it's untagged for that axis
  // (trim_id/option_id null = "all trims" / "no specific color" in the admin
  // tagging model) or matches it exactly — so the visible set naturally
  // changes with both trim and color.
  const relevantImages = (car?.images ?? []).filter((img) =>
    (img.trim_id === null || img.trim_id === selections.trim_id) &&
    (img.option_id === null || img.option_id === selections.paint_id)
  );

  // Виклик API Rule Engine при кожній зміні конфігурації
  useEffect(() => {
    if (!car) return;

    const validateConfiguration = async () => {
      setIsValidating(true);
      setValidationErrors([]);

      try {
        const selectedOptionIds = [
          ...(selections.paint_id !== null ? [selections.paint_id] : []),
          ...selections.selected_options
        ];

        // Відправка даних на бекенд ендпоінт валідації
        const response = await apiFetch('/api/configurator/validate', {
          method: 'POST',
          body: {
            car_id: selections.car_id,
            trim_id: selections.trim_id,
            selected_options: selectedOptionIds
          }
        });

        const data = await response.json();

        if (!response.ok) {
          // Якщо бекенд повертає статус 400, відображаємо помилки
          // і прибираємо стару ціну — вона більше не відповідає поточному вибору
          if (data.errors) {
            setValidationErrors(data.errors);
          }
          setPricing(null);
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

    validateConfiguration();
  }, [car, selections]);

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

  const handleProceedToCheckout = () => {
    if (!car || !currentTrim) return;

    navigate('/checkout', {
      state: {
        car_id: selections.car_id,
        trim_id: selections.trim_id,
        selected_options: [
          ...(selections.paint_id !== null ? [selections.paint_id] : []),
          ...selections.selected_options
        ],
        car_label: `${car.brand} ${car.model_name}`,
        trim_label: currentTrim.name,
      }
    });
  };

  if (isLoadingCar) {
    return <div className="text-center py-20 text-gray-500 text-xl font-bold">Loading configurator...</div>;
  }

  if (!car || !currentTrim) {
    return <div className="text-center py-20 text-red-500 text-xl font-bold">Failed to load car data.</div>;
  }

  return (
    <div>
      <button
        onClick={() => navigate('/')}
        className="flex items-center gap-1.5 text-sm font-semibold text-gray-500 hover:text-red-600 transition-colors mb-4"
      >
        ← Back
      </button>

      <div className="flex flex-col lg:flex-row gap-6 h-[calc(100vh-184px)]">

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
          {relevantImages.length > 0 ? (
            <PhotoCarousel
              key={`${selections.trim_id}-${selections.paint_id}`}
              images={relevantImages.map((img) => img.id)}
              alt={`${car.brand} ${car.model_name}`}
            />
          ) : (
            <>
              <div className="absolute inset-0 z-10 flex items-center justify-center text-gray-300 font-bold text-4xl">
                BASE CAR LAYER
              </div>
              <div
                className="absolute inset-0 z-20 opacity-40 mix-blend-multiply transition-colors duration-500 ease-in-out"
                style={{ backgroundColor: selectedPaint?.hex_code ?? '#f8f9fa' }}
              ></div>
            </>
          )}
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
          {activeTab === 'model' && (
            <div>
              <h3 className="text-xl font-bold mb-4">{car.brand} {car.model_name}</h3>
              <p className="text-sm text-gray-500 mb-1">Base Price</p>
              <p className="text-2xl font-bold text-gray-900">${car.base_price.toLocaleString()}</p>
            </div>
          )}

          {activeTab === 'trim' && (
            <div>
              <h3 className="text-xl font-bold mb-4">Trim Level</h3>
              <div className="space-y-3">
                {car.trims.map(trim => (
                  <div
                    key={trim.id}
                    onClick={() => applyTrimDefaults(trim)}
                    className={`p-4 border rounded-lg transition-colors flex items-center justify-between cursor-pointer ${
                      selections.trim_id === trim.id ? 'border-red-600 bg-red-50' : 'border-gray-200 hover:border-gray-300'
                    }`}
                  >
                    <h4 className="font-bold text-gray-900">{trim.name}</h4>
                    <span className="text-gray-600">
                      {trim.additional_cost > 0 ? `+$${trim.additional_cost.toLocaleString()}` : 'Included'}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {activeTab === 'options' && (
            <div>
              <h3 className="text-xl font-bold mb-4">Additional Options</h3>
              {additionalOptions.length === 0 ? (
                <p className="text-sm text-gray-400 italic">No additional options for this trim.</p>
              ) : (
                <div className="space-y-3">
                  {additionalOptions.map(opt => {
                    const isChecked = selections.selected_options.includes(opt.id);
                    return (
                      <div
                        key={opt.id}
                        className={`p-4 border rounded-lg transition-colors flex items-center justify-between cursor-pointer ${
                          isChecked ? 'border-red-600 bg-red-50' : 'border-gray-200 hover:border-gray-300'
                        }`}
                        onClick={() => toggleOption(opt.id)}
                      >
                        <h4 className="font-bold text-gray-900">{opt.name}</h4>
                        <span className="text-gray-600">+${opt.price.toLocaleString()}</span>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          )}

          {activeTab === 'paint' && (
            <div>
              <h3 className="text-xl font-bold mb-4">Exterior Color</h3>
              {paintOptions.length === 0 ? (
                <p className="text-sm text-gray-400 italic">No color options for this trim.</p>
              ) : (
                <div className="flex gap-4">
                  {paintOptions.map((opt) => (
                    <button
                      key={opt.id}
                      onClick={() => handleColorChange(opt.id)}
                      title={opt.name}
                      className={`w-12 h-12 rounded-full shadow-md border-2 transition-transform ${
                        selections.paint_id === opt.id ? 'border-gray-900 scale-110' : 'border-gray-300 hover:scale-105'
                      }`}
                      style={{ backgroundColor: opt.hex_code ?? '#f8f9fa' }}
                    />
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Підсумок */}
        <div className="group relative overflow-hidden p-6 bg-[linear-gradient(100deg,var(--tw-gradient-stops))] from-zinc-900 via-zinc-900 to-red-900 text-white mt-auto border-t border-zinc-800">
          <RedWindOverlay />
          <div className="relative z-10">
            <div className="flex justify-between items-center mb-4">
              <span className="text-gray-400">Total Price:</span>
              <span className="text-2xl font-bold">
                {pricing ? `$${pricing.total_price.toLocaleString()}` : 'Calculating...'}
              </span>
            </div>

            <button
              onClick={handleProceedToCheckout}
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
      </div>
    </div>
  );
};
