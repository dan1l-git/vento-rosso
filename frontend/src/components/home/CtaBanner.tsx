import { useContext } from 'react';
import { Link } from 'react-router-dom';
import { AuthContext } from '../../context/AuthContext';

// Hidden entirely once logged in — there's nothing left to sign in for.
export const CtaBanner = () => {
  const { user } = useContext(AuthContext);
  if (user) return null;

  return (
    <section className="bg-zinc-900 text-white rounded-2xl p-10 mb-16 flex flex-col sm:flex-row items-center justify-between gap-6">
      <div>
        <h2 className="text-2xl font-bold mb-2">Sign in to save your build</h2>
        <p className="text-gray-400">Track your order and revisit your configuration anytime from My Garage.</p>
      </div>
      <Link
        to="/auth"
        className="bg-red-600 hover:bg-red-700 text-white font-bold px-8 py-3 rounded-lg transition-colors whitespace-nowrap"
      >
        Sign In
      </Link>
    </section>
  );
};
