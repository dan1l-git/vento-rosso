import { Link, Outlet } from 'react-router-dom';

export const Layout = () => {
  return (
    <div className="min-h-screen flex flex-col font-sans bg-gray-200 text-gray-900">

      {/* Навігаційний бар (Header) */}
      <header className="bg-zinc-900 text-white py-4 shadow-md">
        <div className="container mx-auto px-4 flex justify-between items-center">

          {/* Логотип */}
          <Link to="/" className="text-2xl font-bold tracking-widest text-red-600">
            VENTO ROSSO
          </Link>

          {/* Меню навігації */}
          <nav className="flex space-x-6">
            <Link to="/configurator" className="hover:text-red-500 transition-colors">
              Configurator
            </Link>
            <Link to="/cabinet" className="hover:text-red-500 transition-colors">
              My Orders
            </Link>
            <Link to="/admin" className="hover:text-red-500 transition-colors">
              Admin
            </Link>
          </nav>

        </div>
      </header>

      {/* Головний контент */}
      <main className="flex-grow container mx-auto px-4 py-8">
        <Outlet />
      </main>

      {/* Футер */}
      <footer className="bg-zinc-900 text-gray-400 py-6 text-center text-sm border-t border-zinc-800">
        <div className="container mx-auto">
          &copy; {new Date().getFullYear()} Vento Rosso. All rights reserved.
        </div>
      </footer>
    </div>
  );
};