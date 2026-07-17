import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { Layout } from './components/Layout';
import { Configurator } from './pages/Configurator';

// Тимчасові заглушки для інших сторінок
const Home = () => <h1 className="text-3xl font-bold">Welcome to Vento Rosso</h1>;
const Checkout = () => <h1 className="text-3xl font-bold">Checkout</h1>;
const Cabinet = () => <h1 className="text-3xl font-bold">Personal Cabinet</h1>;
const Admin = () => <h1 className="text-3xl font-bold">Admin Dashboard</h1>;

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Home />} />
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