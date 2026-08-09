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
import { CarManagementList } from './pages/CarManagementList';
import { CarEditor } from './pages/CarEditor';
import { AdminManagementList } from './pages/AdminManagementList';
import { AdminEditor } from './pages/AdminEditor';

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
            <Route path="admin/cars" element={
              <ProtectedRoute requiredRole="ADMIN">
                <CarManagementList />
              </ProtectedRoute>
            } />
            <Route path="admin/cars/new" element={
              <ProtectedRoute requiredRole="ADMIN">
                <CarEditor mode="create" />
              </ProtectedRoute>
            } />
            <Route path="admin/cars/:carId" element={
              <ProtectedRoute requiredRole="ADMIN">
                <CarEditor mode="edit" />
              </ProtectedRoute>
            } />
            <Route path="admin/users" element={
              <ProtectedRoute requiredRole="ADMIN">
                <AdminManagementList />
              </ProtectedRoute>
            } />
            <Route path="admin/users/new" element={
              <ProtectedRoute requiredRole="ADMIN">
                <AdminEditor mode="create" />
              </ProtectedRoute>
            } />
            <Route path="admin/users/:userId" element={
              <ProtectedRoute requiredRole="ADMIN">
                <AdminEditor mode="edit" />
              </ProtectedRoute>
            } />
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;