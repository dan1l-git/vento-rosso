import { RedWindOverlay } from '../RedWindOverlay';

interface Props {
  carsSold: number | null;
  happyOwners: number | null;
}

const FEATURE_CARDS = [
  {
    title: 'Custom Configuration',
    body: 'Every trim, paint, and option tailored to you through our interactive configurator.',
  },
  {
    title: 'Premium Materials',
    body: 'Hand-selected finishes and components, chosen for quality that lasts.',
  },
];

export const WhyUs = ({ carsSold, happyOwners }: Props) => (
  <section className="mb-16">
    <h2 className="text-2xl font-bold text-zinc-900 mb-6 text-center">Why Vento Rosso</h2>
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
      {FEATURE_CARDS.map((card) => (
        <div key={card.title} className="bg-gray-50 border border-gray-200 rounded-xl p-6">
          <h3 className="font-bold text-zinc-900 mb-2">{card.title}</h3>
          <p className="text-sm text-gray-500">{card.body}</p>
        </div>
      ))}

      <div className="group relative overflow-hidden bg-gradient-to-br from-zinc-900 via-zinc-900 to-red-900 text-white rounded-xl p-6 flex flex-col justify-center">
        <RedWindOverlay />
        <div className="relative z-10">
          <div className="text-4xl font-bold">{carsSold ?? '—'}</div>
          <div className="text-sm text-gray-400 mt-1">Cars Delivered</div>
        </div>
      </div>
      <div className="group relative overflow-hidden bg-gradient-to-br from-zinc-900 via-zinc-900 to-red-900 text-white rounded-xl p-6 flex flex-col justify-center">
        <RedWindOverlay />
        <div className="relative z-10">
          <div className="text-4xl font-bold">{happyOwners ?? '—'}</div>
          <div className="text-sm text-gray-400 mt-1">Happy Owners</div>
        </div>
      </div>
    </div>
  </section>
);
