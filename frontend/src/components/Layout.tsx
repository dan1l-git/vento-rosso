import { Link, Outlet, useNavigate } from 'react-router-dom';
import { useContext } from 'react';
import { AuthContext } from '../context/AuthContext';

export const Layout = () => {
  const { user, logout } = useContext(AuthContext); // Прибрали role з деструктуризації
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <header className="bg-zinc-900 text-white p-4">
        <div className="container mx-auto flex justify-between items-center">
          <Link to="/" className="text-2xl font-bold text-red-600 uppercase tracking-widest">
            Vento Rosso
          </Link>

          <nav className="flex gap-6 items-center font-medium">
            {/* Меню для АДМІНІСТРАТОРА */}
            {user?.role === 'ADMIN' ? (
              <>
                <Link to="/admin" className="hover:text-red-500 transition-colors">
                  CRM Orders
                </Link>
                <Link to="/admin/cars" className="hover:text-red-500 transition-colors">
                  Car Management
                </Link>
                <Link to="/admin/analytics" className="hover:text-red-500 transition-colors">
                  Analytics
                </Link>
                <Link to="/admin/users" className="hover:text-red-500 transition-colors">
                  Manage Admins
                </Link>
              </>
            ) : (
              /* Меню для КЛІЄНТА або ГОСТЯ */
              <>
                <Link to="/configurator" className="hover:text-red-500 transition-colors">
                  Configurator
                </Link>
                {user && (
                  <Link to="/cabinet" className="hover:text-red-500 transition-colors">
                    My Garage
                  </Link>
                )}
              </>
            )}

            {/* Кнопка авторизації / виходу */}
            {user ? (
              <button
                onClick={handleLogout}
                className="bg-red-600 hover:bg-red-700 px-4 py-2 rounded-md font-bold transition-colors ml-4"
              >
                Logout
              </button>
            ) : (
              <Link
                to="/auth"
                className="bg-red-600 hover:bg-red-700 px-4 py-2 rounded-md font-bold transition-colors ml-4"
              >
                Sign In
              </Link>
            )}
          </nav>
        </div>
      </header>

      <main className="flex-1 container mx-auto p-4">
        <Outlet />
      </main>
    </div>
  );
};