const scrollToCatalog = () => {
  document.getElementById('catalog')?.scrollIntoView({ behavior: 'smooth' });
};

export const Hero = () => (
  <section className="relative rounded-2xl overflow-hidden bg-gradient-to-br from-zinc-900 via-zinc-900 to-red-900 text-white px-8 py-24 mb-16 text-center">
    <p className="uppercase tracking-[0.3em] text-red-400 font-semibold text-sm mb-4">Italian Craftsmanship</p>
    <h1 className="text-4xl sm:text-5xl font-bold mb-4">Build Your Vento Rosso</h1>
    <p className="text-gray-300 max-w-xl mx-auto mb-8">
      Explore our lineup and configure every detail — trim, paint, and options — to make it yours.
    </p>
    <button
      onClick={scrollToCatalog}
      className="bg-red-600 hover:bg-red-700 text-white font-bold px-8 py-3 rounded-lg transition-colors"
    >
      Explore Models
    </button>
  </section>
);
