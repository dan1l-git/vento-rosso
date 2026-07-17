import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { Layout } from './components/Layout';
import { Configurator } from './pages/Configurator';
import { Checkout } from './pages/Checkout';

// Тимчасові заглушки для тих сторінок, які ми ще не зробили
const Cabinet = () => <h1 className="text-3xl font-bold">Personal Cabinet</h1>;
const Admin = () => <h1 className="text-3xl font-bold">Admin Dashboard</h1>;

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<h1 className="text-3xl font-bold">Welcome to Vento Rosso</h1>} />
          <Route path="configurator" element={<Configurator />} />
          <Route path="checkout" element={<Checkout />} />
          <Route path="cabinet" element={<Cabinet />} />
          <Route path="admin" element={<Admin />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;