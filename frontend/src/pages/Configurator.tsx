import { useState } from 'react';

// Типи для наших вкладок
type Tab = 'model' | 'trim' | 'paint' | 'options';

export const Configurator = () => {
  // Стан для активної вкладки
  const [activeTab, setActiveTab] = useState<Tab>('model');

  // Стан для обраних конфігурацій
  const [selections, setSelections] = useState({
    model: 'Vento R1',
    trim: 'Sport',
    paint: '#dc3545', // Червоний за замовчуванням
    wheels: 'Standard 18"',
  });

  // Допоміжна функція для зміни кольору
  const handleColorChange = (colorCode: string) => {
    setSelections({ ...selections, paint: colorCode });
  };

  return (
    <div className="flex flex-col lg:flex-row gap-6 h-[calc(100vh-140px)]">

      {/* ЛІВА ЧАСТИНА: Візуальний Preview (Viewport) */}
      <div className="lg:w-2/3 bg-white rounded-xl shadow-sm border border-gray-200 relative overflow-hidden flex items-center justify-center p-8">

        {/* Імітація системи шарів (Dynamic Layering) */}
        <div className="relative w-full max-w-2xl aspect-video bg-gray-100 rounded-lg overflow-hidden flex items-center justify-center shadow-inner">

          {/* Базовий шар (Тіні, фон, або базовий силует) */}
          <div className="absolute inset-0 z-10 flex items-center justify-center text-gray-300 font-bold text-4xl">
            BASE CAR LAYER
          </div>

          {/* Шар кольору (Динамічно змінюється) */}
          <div
            className="absolute inset-0 z-20 opacity-40 mix-blend-multiply transition-colors duration-500 ease-in-out"
            style={{ backgroundColor: selections.paint }}
          ></div>

          {/* Шар деталей (Диски, скло, фари - вони завжди поверх кольору) */}
          <div className="absolute inset-0 z-30 border-4 border-dashed border-gray-400 rounded-lg m-8 flex items-end justify-center pb-4">
            <span className="bg-black text-white px-4 py-1 rounded-full text-sm">
              Selected: {selections.model} | {selections.trim}
            </span>
          </div>

        </div>
      </div>

      {/* ПРАВА ЧАСТИНА: Панель керування (Controls) */}
      <div className="lg:w-1/3 bg-white rounded-xl shadow-sm border border-gray-200 flex flex-col overflow-hidden">

        {/* Навігація по кроках */}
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

        {/* Контент вкладок */}
        <div className="p-6 flex-grow overflow-y-auto">
          {activeTab === 'model' && (
            <div>
              <h3 className="text-xl font-bold mb-4">Select Model</h3>
              <div className="p-4 border-2 border-red-600 rounded-lg cursor-pointer bg-red-50">
                <h4 className="font-bold text-lg">Vento R1</h4>
                <p className="text-sm text-gray-600">Base Price: $45,000</p>
              </div>
            </div>
          )}

          {activeTab === 'paint' && (
            <div>
              <h3 className="text-xl font-bold mb-4">Exterior Color</h3>
              <div className="flex gap-4">
                {/* Палітра кольорів */}
                {[
                  { name: 'Rosso Corsa', hex: '#dc3545' },
                  { name: 'Nero', hex: '#212529' },
                  { name: 'Bianco', hex: '#f8f9fa' },
                  { name: 'Azzurro', hex: '#0dcaf0' }
                ].map((color) => (
                  <button
                    key={color.hex}
                    onClick={() => handleColorChange(color.hex)}
                    title={color.name}
                    className={`w-12 h-12 rounded-full shadow-md border-2 transition-transform ${
                      selections.paint === color.hex ? 'border-gray-900 scale-110' : 'border-gray-300 hover:scale-105'
                    }`}
                    style={{ backgroundColor: color.hex }}
                  />
                ))}
              </div>
            </div>
          )}

          {(activeTab === 'trim' || activeTab === 'options') && (
            <div className="text-gray-500 italic">
              Data for {activeTab} will be loaded from the API...
            </div>
          )}
        </div>

        {/* Нижня панель підсумку */}
        <div className="p-6 bg-zinc-900 text-white mt-auto">
          <div className="flex justify-between items-center mb-4">
            <span className="text-gray-400">Estimated Total:</span>
            <span className="text-2xl font-bold">$45,000</span>
          </div>
          <button className="w-full bg-red-600 hover:bg-red-700 text-white font-bold py-3 rounded-lg transition-colors">
            Proceed to Checkout
          </button>
        </div>

      </div>
    </div>
  );
};