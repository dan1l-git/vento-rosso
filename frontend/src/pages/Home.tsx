import { useHomeData } from '../hooks/useHomeData';
import { Hero } from '../components/home/Hero';
import { CarCatalogGrid } from '../components/home/CarCatalogGrid';
import { WhyUs } from '../components/home/WhyUs';
import { CtaBanner } from '../components/home/CtaBanner';

export const Home = () => {
  const { cars, stats, loading } = useHomeData();

  return (
    <div>
      <Hero />

      <section id="catalog" className="mb-16">
        <h2 className="text-2xl font-bold text-zinc-900 mb-6 text-center">Our Lineup</h2>
        {loading ? (
          <div className="text-center py-20 text-gray-500 text-xl font-bold">Loading catalog...</div>
        ) : (
          <CarCatalogGrid cars={cars} />
        )}
      </section>

      <WhyUs carsSold={stats?.cars_sold ?? null} happyOwners={stats?.happy_owners ?? null} />

      <CtaBanner />
    </div>
  );
};
