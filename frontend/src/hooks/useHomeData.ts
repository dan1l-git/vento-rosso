import { useState, useEffect } from 'react';
import { apiFetch } from '../utils/apiFetch';

export interface CatalogCar {
  id: number;
  brand: string;
  model_name: string;
  base_price: number;
  description: string | null;
  cover_image_id: number | null;
  engine: string | null;
}

export interface PublicStats {
  cars_sold: number;
  happy_owners: number;
}

// One-shot REST load on page mount — this is marketing/catalog content, not
// realtime data, so no socket subscription (unlike useAnalyticsData).
export function useHomeData() {
  const [cars, setCars] = useState<CatalogCar[]>([]);
  const [stats, setStats] = useState<PublicStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchHomeData = async () => {
      try {
        const [carsRes, statsRes] = await Promise.all([
          apiFetch('/api/cars'),
          apiFetch('/api/analytics/public-stats'),
        ]);

        if (carsRes.ok) {
          setCars(await carsRes.json());
        }
        if (statsRes.ok) {
          const { data } = await statsRes.json();
          setStats(data);
        }
      } catch (error) {
        console.error('Failed to fetch home data', error);
      } finally {
        setLoading(false);
      }
    };

    fetchHomeData();
  }, []);

  return { cars, stats, loading };
}
