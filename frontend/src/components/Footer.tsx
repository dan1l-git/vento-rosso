import { Link } from 'react-router-dom';

// Contact details below are placeholders — TODO: replace with real data.
export const Footer = () => (
  <footer className="bg-zinc-900 text-gray-400 mt-auto">
    <div className="container mx-auto px-4 py-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <p className="text-red-600 font-bold uppercase tracking-widest text-sm">Vento Rosso</p>

      <nav className="flex flex-wrap items-center gap-x-6 gap-y-2 text-sm">
        <Link to="/" className="hover:text-red-500 transition-colors">Home</Link>
        <a href="/#catalog" className="hover:text-red-500 transition-colors">Models</a>
        <Link to="/auth" className="hover:text-red-500 transition-colors">Sign In</Link>
      </nav>

      <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-sm">
        <span>hello@ventorosso.example</span>
        <span>+1 (555) 010-0100</span>
      </div>
    </div>

    <div className="border-t border-zinc-800 text-center text-xs py-3">
      © {new Date().getFullYear()} Vento Rosso. All rights reserved.
    </div>
  </footer>
);
