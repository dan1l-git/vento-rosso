import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { BentoGrid, type BentoCardConfig } from '../bento/BentoGrid';
import type { CatalogCar } from '../../hooks/useHomeData';

interface Props {
  cars: CatalogCar[];
}

const carImageUrl = (car: CatalogCar) => (car.cover_image_id ? `/api/cars/images/${car.cover_image_id}` : null);

const CarPhoto = ({ car, className }: { car: CatalogCar; className: string }) => {
  const src = carImageUrl(car);
  return (
    <div className={`rounded-lg overflow-hidden bg-gray-200 ${className}`}>
      {src ? (
        <img src={src} alt={`${car.brand} ${car.model_name}`} className="w-full h-full object-cover" />
      ) : (
        <div className="w-full h-full flex items-center justify-center text-gray-400 text-sm font-medium">No photo yet</div>
      )}
    </div>
  );
};

export const CarCatalogGrid = ({ cars }: Props) => {
  const navigate = useNavigate();
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const handleCardClick = (id: string) => {
    setExpandedId((prev) => (prev === id ? null : id));
  };

  if (cars.length === 0) {
    return (
      <div className="text-center py-16 text-gray-500 font-medium border border-dashed border-gray-300 rounded-xl">
        The catalog is empty right now — check back soon.
      </div>
    );
  }

  const cards: BentoCardConfig[] = cars.map((car) => ({
    id: String(car.id),
    title: `${car.brand} ${car.model_name}`,
    expandable: true,
    compactContent: (isAnyExpanded) => (
      <div className="w-full flex flex-col items-center">
        <CarPhoto car={car} className="w-full h-32 mb-2" />
        <div className={`font-bold text-zinc-900 ${isAnyExpanded ? 'text-sm' : 'text-lg'}`}>
          From ${car.base_price.toLocaleString()}
        </div>
      </div>
    ),
    expandedContent: (
      // One scrollable column: photo always full-width on top (shrink-0 so
      // it keeps its aspect-video shape), details below. Scrolling the whole
      // block (not just the text) means the photo never gets clipped if the
      // tile is shorter than the content — only the details fall below the
      // fold.
      <div className="h-full w-full flex flex-col overflow-y-auto">
        <CarPhoto car={car} className="w-full aspect-video shrink-0 mb-3" />

        {car.description && <p className="text-gray-600 text-sm mb-2">{car.description}</p>}
        {car.engine && (
          <p className="text-sm text-gray-500 mb-1">
            <span className="font-semibold text-zinc-900">Engine:</span> {car.engine}
          </p>
        )}
        <p className="text-xl font-bold text-zinc-900 mb-3">${car.base_price.toLocaleString()}</p>

        <button
          onClick={(e) => {
            // Stop propagation — the tile's own onClick would otherwise
            // collapse it right after this navigates away.
            e.stopPropagation();
            navigate(`/configurator/${car.id}`);
          }}
          className="bg-red-600 hover:bg-red-700 text-white font-bold py-2 rounded-lg transition-colors"
        >
          → Configurate
        </button>
      </div>
    ),
  }));

  return <BentoGrid cards={cards} expandedId={expandedId} onCardClick={handleCardClick} rowHeight="260px" />;
};
