import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { Layout } from './components/Layout';
import { Configurator } from './pages/Configurator';
import { Checkout } from './pages/Checkout';
import { Cabinet } from './pages/Cabinet';
import { Auth } from './pages/Auth';
import { Admin } from './pages/Admin';
import { AuthProvider } from './context/AuthContext';
import { ProtectedRoute } from './components/ProtectedRoute';
import { Analytics } from './pages/Analytics';

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<Layout />}>
            <Route index element={<h1 className="text-3xl font-bold">Welcome to Vento Rosso</h1>} />
            <Route path="configurator" element={<Configurator />} />
            <Route path="auth" element={<Auth />} />

            {/* Захищені роути */}
            <Route path="checkout" element={
                <ProtectedRoute>
                    <Checkout/>
                </ProtectedRoute>
            } />
            <Route path="admin/analytics" element={
                <ProtectedRoute requiredRole="ADMIN">
                    <Analytics />
                </ProtectedRoute>
            } />
            <Route path="cabinet" element={
              <ProtectedRoute>
                <Cabinet />
              </ProtectedRoute>
            } />
            <Route path="admin" element={
              <ProtectedRoute requiredRole="ADMIN">
                <Admin />
              </ProtectedRoute>
            } />
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;