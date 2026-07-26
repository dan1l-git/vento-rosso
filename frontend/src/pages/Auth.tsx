import { useState, useContext } from 'react';
import { useNavigate } from 'react-router-dom';
import { AuthContext } from '../context/AuthContext';

type AuthStep = 'CHECK_EMAIL' | 'LOGIN' | 'REGISTER';

export const Auth = () => {
  const [step, setStep] = useState<AuthStep>('CHECK_EMAIL');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [phone, setPhone] = useState('');
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const { login } = useContext(AuthContext);
  const navigate = useNavigate();

  const handleEmailCheck = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setError('');

    try {
      const res = await fetch('/api/users/check-email', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email })
      });
      const data = await res.json();

      if (data.exists) {
        setStep('LOGIN');
      } else {
        setStep('REGISTER');
      }
    } catch (err) {
      setError('Network error. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setError('');

    try {
      const res = await fetch('/api/users/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password })
      });
      const data = await res.json();

      if (res.ok) {
        login(data.access_token, data.user);
        navigate(data.user.role === 'ADMIN' ? '/admin' : '/cabinet');
      } else {
        setError(data.error || 'Invalid credentials');
      }
    } catch (err) {
      setError('Login failed. Try again.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setError('');

    try {
      const res = await fetch('/api/users/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password, first_name: firstName, last_name: lastName, phone })
      });

      if (res.ok) {
        // Одразу логінимо після успішної реєстрації
        await handleLogin(e);
      } else {
        const data = await res.json();
        setError(data.error || 'Registration failed');
      }
    } catch (err) {
      setError('Registration failed. Try again.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-[70vh] flex items-center justify-center">
      <div className="bg-white p-8 rounded-xl shadow-md border border-gray-100 w-full max-w-md">
        <h2 className="text-3xl font-bold mb-2 text-center text-zinc-900">
          {step === 'CHECK_EMAIL' ? 'Welcome' : step === 'LOGIN' ? 'Welcome Back' : 'Create Account'}
        </h2>
        <p className="text-center text-gray-500 mb-6">
          {step === 'CHECK_EMAIL' ? 'Enter your email to continue' : email}
        </p>

        {error && <div className="mb-4 p-3 bg-red-100 text-red-700 rounded-lg text-sm text-center">{error}</div>}

        <form onSubmit={step === 'CHECK_EMAIL' ? handleEmailCheck : step === 'LOGIN' ? handleLogin : handleRegister} className="space-y-4">

          {step === 'CHECK_EMAIL' && (
            <div>
              <input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="name@example.com" className="w-full p-3 border rounded-lg focus:ring-2 focus:ring-red-500 outline-none" />
            </div>
          )}

          {step === 'REGISTER' && (
            <div className="grid grid-cols-2 gap-4">
              <input required type="text" value={firstName} onChange={(e) => setFirstName(e.target.value)} placeholder="First Name" className="w-full p-3 border rounded-lg focus:ring-2 focus:ring-red-500 outline-none" />
              <input required type="text" value={lastName} onChange={(e) => setLastName(e.target.value)} placeholder="Last Name" className="w-full p-3 border rounded-lg focus:ring-2 focus:ring-red-500 outline-none" />
              <input required type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="Phone Number" className="col-span-2 w-full p-3 border rounded-lg focus:ring-2 focus:ring-red-500 outline-none" />
            </div>
          )}

          {(step === 'LOGIN' || step === 'REGISTER') && (
            <div>
              <input required type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password" className="w-full p-3 border rounded-lg focus:ring-2 focus:ring-red-500 outline-none" />
            </div>
          )}

          <button type="submit" disabled={isLoading} className="w-full bg-red-600 hover:bg-red-700 text-white font-bold py-3 rounded-lg transition-colors disabled:bg-red-400 mt-4">
            {isLoading ? 'Processing...' : step === 'CHECK_EMAIL' ? 'Continue' : step === 'LOGIN' ? 'Sign In' : 'Sign Up'}
          </button>
        </form>

        {step !== 'CHECK_EMAIL' && (
          <button type="button" onClick={() => setStep('CHECK_EMAIL')} className="w-full text-sm text-gray-500 mt-4 hover:text-gray-800">
            ← Use a different email
          </button>
        )}
      </div>
    </div>
  );
};