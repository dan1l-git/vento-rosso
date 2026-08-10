import { useState, useEffect, useRef } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { apiFetch } from '../utils/apiFetch';

type Tab = 'basics' | 'trims' | 'options' | 'photos';
const ANGLES = ['FRONT', 'SIDE', 'REAR', 'INTERIOR', 'THREE_QUARTER'];

interface TrimInfo {
  id: number;
  name: string;
  additional_cost: number;
}

interface ImageInfo {
  id: number;
  angle: string;
  trim_id: number | null;
  option_id: number | null;
}

interface CarDetailsAdmin {
  id: number;
  brand: string;
  model_name: string;
  description: string | null;
  base_price: number;
  is_active: boolean;
  trims: (TrimInfo & { options: { id: number }[] })[];
  images: ImageInfo[];
}

interface CatalogOption {
  id: number;
  category_id: number;
  name: string;
  base_price: number;
  hex_code: string | null;
  visual_asset_url: string | null;
}

interface CatalogCategory {
  id: number;
  name: string;
  ui_type: string;
}

interface PendingUpload {
  file: File;
  angle: string;
  trimId: string;
  optionId: string;
}

const rgbToHex = (r: number, g: number, b: number) =>
  '#' + [r, g, b].map((c) => c.toString(16).padStart(2, '0')).join('');

// Lets the admin click anywhere on the uploaded swatch photo to sample the
// exact paint color instead of eyeballing it on a color wheel — a car
// dealership admin usually has no idea what hex code a color is, but can
// point at a photo of it. Uses canvas pixel data so it works in every
// browser (unlike the native color input's eyedropper, which only Chrome/
// Edge support).
const SwatchColorPicker = ({ file, onPick }: { file: File; onPick: (hex: string) => void }) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [imgUrl, setImgUrl] = useState<string | null>(null);

  useEffect(() => {
    const url = URL.createObjectURL(file);
    setImgUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext('2d');
    if (!imgUrl || !canvas || !ctx) return;

    const img = new Image();
    img.onload = () => {
      const maxWidth = 240;
      const scale = Math.min(1, maxWidth / img.width);
      canvas.width = img.width * scale;
      canvas.height = img.height * scale;
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
    };
    img.src = imgUrl;
  }, [imgUrl]);

  const handleClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext('2d');
    if (!canvas || !ctx) return;

    const rect = canvas.getBoundingClientRect();
    const x = Math.round((e.clientX - rect.left) * (canvas.width / rect.width));
    const y = Math.round((e.clientY - rect.top) * (canvas.height / rect.height));
    const [r, g, b] = ctx.getImageData(x, y, 1, 1).data;
    onPick(rgbToHex(r, g, b));
  };

  if (!imgUrl) return null;

  return (
    <div>
      <label className="block text-xs text-gray-500 mb-1">Click the photo to sample the color</label>
      <canvas ref={canvasRef} onClick={handleClick} className="rounded-md border border-gray-300 cursor-crosshair block" />
    </div>
  );
};

// Невеличка форма створення нової опції "на льоту" — своя, бо для кожної
// комплектації вона повинна мати незалежний стан полів вводу.
const NewOptionForm = ({
  categories,
  onSubmit,
}: {
  categories: CatalogCategory[];
  onSubmit: (data: { name: string; category_id: number; base_price: number; hex_code: string; file: File | null }) => Promise<void>;
}) => {
  const [name, setName] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [basePrice, setBasePrice] = useState('0');
  const [hexCode, setHexCode] = useState('#ff0000');
  const [file, setFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);

  // Категорія визначає, чи ця опція взагалі є "кольором" — лінк на реальну
  // категорію з бекенду (ui_type: 'color_hex', напр. "Paint"), а не здогадка.
  const selectedCategory = categories.find((c) => String(c.id) === categoryId);
  const isColorCategory = selectedCategory?.ui_type === 'color_hex';

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name || !categoryId) return;
    setSubmitting(true);
    try {
      // hex_code надсилається лише для кольорових категорій — колірний пікер
      // завжди має валідне значення, тому "колір без кольору" (як сталось із
      // Yellow через текстове поле раніше) структурно неможливий.
      await onSubmit({ name, category_id: Number(categoryId), base_price: Number(basePrice), hex_code: isColorCategory ? hexCode : '', file });
      setName(''); setCategoryId(''); setBasePrice('0'); setHexCode('#ff0000'); setFile(null);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="p-3 bg-white rounded-lg border border-dashed border-gray-300 space-y-3">
      <div className="flex flex-wrap items-end gap-2">
        <div>
          <label className="block text-xs text-gray-500 mb-1">New option name</label>
          <input value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Racing Yellow"
                 className="p-2 text-sm border border-gray-300 rounded-md w-40" />
        </div>
        <div>
          <label className="block text-xs text-gray-500 mb-1">Category</label>
          <select value={categoryId} onChange={(e) => setCategoryId(e.target.value)} className="p-2 text-sm border border-gray-300 rounded-md">
            <option value="">Select...</option>
            {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-xs text-gray-500 mb-1">Price</label>
          <input type="number" value={basePrice} onChange={(e) => setBasePrice(e.target.value)}
                 className="p-2 text-sm border border-gray-300 rounded-md w-24" />
        </div>
        {isColorCategory && (
          <div>
            <label className="block text-xs text-gray-500 mb-1">Color</label>
            <input type="color" required value={hexCode} onChange={(e) => setHexCode(e.target.value)}
                   className="h-9 w-14 p-1 border border-gray-300 rounded-md cursor-pointer" />
          </div>
        )}
        <div>
          <label className="block text-xs text-gray-500 mb-1">{isColorCategory ? 'Swatch photo' : 'Swatch (optional)'}</label>
          <input type="file" accept="image/*" onChange={(e) => setFile(e.target.files?.[0] ?? null)} className="text-xs" />
        </div>
        <button type="submit" disabled={submitting || !name || !categoryId}
                className="bg-zinc-900 hover:bg-zinc-700 text-white text-sm font-bold px-4 py-2 rounded-md disabled:bg-gray-300">
          {submitting ? 'Adding...' : 'Create & Link'}
        </button>
      </div>

      {isColorCategory && file && <SwatchColorPicker file={file} onPick={setHexCode} />}
    </form>
  );
};

export const CarEditor = ({ mode }: { mode: 'create' | 'edit' }) => {
  const navigate = useNavigate();
  const { carId: carIdParam } = useParams();

  const [tab, setTab] = useState<Tab>('basics');
  const [carId, setCarId] = useState<number | null>(null);
  const [loadingCar, setLoadingCar] = useState(mode === 'edit');

  // Basics
  const [brand, setBrand] = useState('');
  const [modelName, setModelName] = useState('');
  const [description, setDescription] = useState('');
  const [basePrice, setBasePrice] = useState('0');
  const [isActive, setIsActive] = useState(false);
  const [savingBasics, setSavingBasics] = useState(false);

  // Trims
  const [trims, setTrims] = useState<TrimInfo[]>([]);
  const [trimName, setTrimName] = useState('');
  const [trimCost, setTrimCost] = useState('0');

  // Options
  const [catalogOptions, setCatalogOptions] = useState<CatalogOption[]>([]);
  const [catalogCategories, setCatalogCategories] = useState<CatalogCategory[]>([]);
  const [catalogLoaded, setCatalogLoaded] = useState(false);
  const [linkedOptions, setLinkedOptions] = useState<Record<number, number[]>>({});

  // Photos
  const [images, setImages] = useState<ImageInfo[]>([]);
  const [pending, setPending] = useState<PendingUpload[]>([]);
  const [editingImageId, setEditingImageId] = useState<number | null>(null);
  const [editDraft, setEditDraft] = useState<{ trimId: string; optionId: string }>({ trimId: '', optionId: '' });

  // Завантаження існуючого авто в режимі редагування — вкладки одразу
  // всі доступні, на відміну від create, де вони розблоковуються послідовно.
  useEffect(() => {
    if (mode !== 'edit' || !carIdParam) return;
    const load = async () => {
      setLoadingCar(true);
      try {
        const res = await apiFetch(`/api/cars/admin/${carIdParam}`);
        if (!res.ok) {
          alert('Car not found');
          navigate('/admin/cars');
          return;
        }
        const data: CarDetailsAdmin = await res.json();
        setCarId(data.id);
        setBrand(data.brand);
        setModelName(data.model_name);
        setDescription(data.description ?? '');
        setBasePrice(String(data.base_price));
        setIsActive(data.is_active);
        setTrims(data.trims.map((t) => ({ id: t.id, name: t.name, additional_cost: t.additional_cost })));

        const linked: Record<number, number[]> = {};
        data.trims.forEach((t) => { linked[t.id] = t.options.map((o) => o.id); });
        setLinkedOptions(linked);
        setImages(data.images);
      } catch (error) {
        console.error('Failed to load car', error);
      } finally {
        setLoadingCar(false);
      }
    };
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode, carIdParam]);

  // Каталог опцій — лінивий, вантажиться один раз при першому вході на вкладку "options"
  useEffect(() => {
    if (tab !== 'options' || catalogLoaded) return;
    const loadCatalog = async () => {
      try {
        const [optRes, catRes] = await Promise.all([apiFetch('/api/options'), apiFetch('/api/options/categories')]);
        if (optRes.ok) setCatalogOptions(await optRes.json());
        if (catRes.ok) setCatalogCategories(await catRes.json());
      } catch (error) {
        console.error('Failed to load options catalog', error);
      } finally {
        setCatalogLoaded(true);
      }
    };
    loadCatalog();
  }, [tab, catalogLoaded]);

  const handleCreateCar = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!brand || !modelName) return;
    setSavingBasics(true);
    try {
      const res = await apiFetch('/api/cars', {
        method: 'POST',
        body: { brand, model_name: modelName, description: description || null, base_price: Number(basePrice), is_active: false },
      });
      if (res.ok) {
        const data = await res.json();
        // Переходимо на "справжній" URL з реальним car_id (замість /new) — інакше
        // reload/поділитись посиланням на щойно створене авто неможливо.
        // Це ремонтує CarEditor у режимі edit, який сам довантажить щойно створені дані.
        navigate(`/admin/cars/${data.car_id}`, { replace: true });
      } else {
        alert('Failed to create car');
      }
    } finally {
      setSavingBasics(false);
    }
  };

  const handleSaveBasics = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!carId) return;
    setSavingBasics(true);
    try {
      const res = await apiFetch(`/api/cars/${carId}`, {
        method: 'PATCH',
        body: { brand, model_name: modelName, description, base_price: Number(basePrice) },
      });
      if (!res.ok) alert('Failed to save changes');
    } finally {
      setSavingBasics(false);
    }
  };

  const togglePublish = async () => {
    if (!carId) return;
    const next = !isActive;
    const res = await apiFetch(`/api/cars/${carId}`, { method: 'PATCH', body: { is_active: next } });
    if (res.ok) setIsActive(next);
    else alert('Failed to update publish status');
  };

  const handleDeleteCar = async () => {
    if (!carId) return;
    if (!window.confirm(`Permanently delete "${brand} ${modelName}"? This cannot be undone.`)) return;

    const res = await apiFetch(`/api/cars/${carId}`, { method: 'DELETE' });
    if (res.ok) {
      navigate('/admin/cars');
    } else {
      const data = await res.json().catch(() => null);
      // Most common cause: this car's trims already have real orders against
      // them — the backend blocks the delete rather than orphaning orders.
      alert(data?.error ?? 'Failed to delete car');
    }
  };

  const handleAddTrim = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!carId || !trimName) return;
    const res = await apiFetch(`/api/cars/${carId}/trims`, {
      method: 'POST',
      body: { name: trimName, additional_cost: Number(trimCost) },
    });
    if (res.ok) {
      const data = await res.json();
      setTrims((prev) => [...prev, { id: data.trim_id, name: trimName, additional_cost: Number(trimCost) }]);
      setTrimName(''); setTrimCost('0');
    } else {
      alert('Failed to add trim');
    }
  };

  const linkOption = async (trimId: number, optionId: number) => {
    const res = await apiFetch('/api/cars/trims/' + trimId + '/options', {
      method: 'POST',
      body: { option_id: optionId },
    });
    if (res.ok || res.status === 409) {
      setLinkedOptions((prev) => {
        const current = prev[trimId] ?? [];
        return current.includes(optionId) ? prev : { ...prev, [trimId]: [...current, optionId] };
      });
    } else {
      alert('Failed to link option to trim');
    }
  };

  const unlinkOption = async (trimId: number, optionId: number) => {
    const res = await apiFetch(`/api/cars/trims/${trimId}/options/${optionId}`, { method: 'DELETE' });
    if (res.ok) {
      setLinkedOptions((prev) => ({ ...prev, [trimId]: (prev[trimId] ?? []).filter((id) => id !== optionId) }));
    } else {
      alert('Failed to remove option from trim');
    }
  };

  const toggleOptionLink = (trimId: number, optionId: number, currentlyLinked: boolean) =>
    currentlyLinked ? unlinkOption(trimId, optionId) : linkOption(trimId, optionId);

  const handleCreateOption = async (
    trimId: number,
    data: { name: string; category_id: number; base_price: number; hex_code: string; file: File | null }
  ) => {
    const formData = new FormData();
    formData.append('name', data.name);
    formData.append('category_id', String(data.category_id));
    formData.append('base_price', String(data.base_price));
    if (data.hex_code) formData.append('hex_code', data.hex_code);
    if (data.file) formData.append('file', data.file);

    const res = await apiFetch('/api/options', { method: 'POST', body: formData });
    if (!res.ok) { alert('Failed to create option'); return; }
    const created = await res.json();
    const newOption: CatalogOption = {
      id: created.option_id, category_id: data.category_id, name: data.name,
      base_price: data.base_price, hex_code: data.hex_code || null, visual_asset_url: created.url ?? null,
    };
    setCatalogOptions((prev) => [...prev, newOption]);
    await linkOption(trimId, newOption.id);
  };

  const handleFilesSelected = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files ?? []);
    setPending((prev) => [...prev, ...files.map((file) => ({ file, angle: 'FRONT', trimId: '', optionId: '' }))]);
    e.target.value = '';
  };

  const updatePending = (idx: number, field: keyof PendingUpload, value: string) => {
    setPending((prev) => prev.map((p, i) => (i === idx ? { ...p, [field]: value } : p)));
  };

  const uploadPending = async (idx: number) => {
    if (!carId) return;
    const item = pending[idx];
    const formData = new FormData();
    formData.append('file', item.file);
    formData.append('angle', item.angle);
    if (item.trimId) formData.append('trim_id', item.trimId);
    if (item.optionId) formData.append('option_id', item.optionId);

    const res = await apiFetch(`/api/cars/${carId}/images`, { method: 'POST', body: formData });
    if (res.ok) {
      const data = await res.json();
      setImages((prev) => [...prev, {
        id: data.image_id, angle: item.angle,
        trim_id: item.trimId ? Number(item.trimId) : null,
        option_id: item.optionId ? Number(item.optionId) : null,
      }]);
      setPending((prev) => prev.filter((_, i) => i !== idx));
    } else {
      alert('Failed to upload image');
    }
  };

  const startEditImage = (img: ImageInfo) => {
    setEditingImageId(img.id);
    setEditDraft({ trimId: img.trim_id !== null ? String(img.trim_id) : '', optionId: img.option_id !== null ? String(img.option_id) : '' });
  };

  const saveImageEdit = async (imageId: number) => {
    const trim_id = editDraft.trimId ? Number(editDraft.trimId) : null;
    const option_id = editDraft.optionId ? Number(editDraft.optionId) : null;
    const res = await apiFetch(`/api/cars/images/${imageId}`, { method: 'PATCH', body: { trim_id, option_id } });
    if (res.ok) {
      setImages((prev) => prev.map((img) => (img.id === imageId ? { ...img, trim_id, option_id } : img)));
      setEditingImageId(null);
    } else {
      alert('Failed to update image');
    }
  };

  const deleteImage = async (imageId: number) => {
    if (!window.confirm('Delete this photo? This cannot be undone.')) return;
    const res = await apiFetch(`/api/cars/images/${imageId}`, { method: 'DELETE' });
    if (res.ok) {
      setImages((prev) => prev.filter((img) => img.id !== imageId));
    } else {
      alert('Failed to delete image');
    }
  };

  const trimName_ = (trimId: number | null) => trimId === null ? 'All trims' : trims.find((t) => t.id === trimId)?.name ?? `Trim #${trimId}`;
  const optionName = (optionId: number | null) => optionId === null ? 'No color' : catalogOptions.find((o) => o.id === optionId)?.name ?? `Option #${optionId}`;

  // Тільки кольори, що реально прив'язані хоч до однієї комплектації цього
  // авто — не весь глобальний каталог (інакше в dropdown лізуть кольори
  // інших машин, яких на цьому авто взагалі немає).
  const allLinkedOptionIds = new Set(Object.values(linkedOptions).flat());
  const carColorOptions = catalogOptions.filter((o) => o.hex_code && allLinkedOptionIds.has(o.id));

  if (loadingCar) {
    return <div className="text-center py-20 text-gray-500 text-xl font-bold">Loading car...</div>;
  }

  const tabsUnlocked = mode === 'edit' || carId !== null;

  return (
    <div className="bg-white p-8 rounded-xl shadow-lg border border-gray-100">

      <button
        onClick={() => navigate('/admin/cars')}
        className="flex items-center gap-1.5 text-sm font-semibold text-gray-500 hover:text-red-600 transition-colors mb-6"
      >
        ← Back to Car Management
      </button>

      <div className="flex justify-between items-start mb-8">
        <div>
          <h1 className="text-3xl font-bold text-zinc-900 mb-2">
            {mode === 'create' ? 'Create Car' : `Edit: ${brand} ${modelName}`}
          </h1>
          <p className="text-gray-500">Basics, trims, options and photo gallery — all in one place.</p>
        </div>
        {carId !== null && (
          <div className="flex items-center gap-3">
            <span className={`text-xs font-bold uppercase tracking-wide px-3 py-1.5 rounded-full ${isActive ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'}`}>
              {isActive ? 'Published' : 'Draft'}
            </span>
            <button
              onClick={togglePublish}
              className={`text-sm font-bold px-4 py-2 rounded-lg transition-colors ${isActive ? 'bg-gray-200 hover:bg-gray-300 text-gray-800' : 'bg-red-600 hover:bg-red-700 text-white'}`}
            >
              {isActive ? 'Unpublish' : 'Publish'}
            </button>
            <button
              onClick={handleDeleteCar}
              className="text-sm font-bold px-4 py-2 rounded-lg border border-red-300 text-red-600 hover:bg-red-50 transition-colors"
            >
              Delete Car
            </button>
          </div>
        )}
      </div>

      <div className="flex border-b border-gray-200 mb-6">
        {(['basics', 'trims', 'options', 'photos'] as Tab[]).map((t) => (
          <button
            key={t}
            disabled={t !== 'basics' && !tabsUnlocked}
            onClick={() => setTab(t)}
            className={`px-5 py-3 text-sm font-semibold uppercase tracking-wider transition-colors border-b-2 ${
              tab === t ? 'border-red-600 text-red-600' : 'border-transparent text-gray-500 hover:text-gray-900'
            } ${t !== 'basics' && !tabsUnlocked ? 'opacity-40 cursor-not-allowed' : ''}`}
          >
            {t}
          </button>
        ))}
      </div>

      {tab === 'basics' && (
        <form onSubmit={carId === null ? handleCreateCar : handleSaveBasics} className="max-w-lg space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Brand</label>
            <input required value={brand} onChange={(e) => setBrand(e.target.value)}
                   className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 outline-none" placeholder="Vento Rosso" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Model name</label>
            <input required value={modelName} onChange={(e) => setModelName(e.target.value)}
                   className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 outline-none" placeholder="R1" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Description (optional)</label>
            <textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={4}
                      className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 outline-none resize-y"
                      placeholder="A short pitch for this car — shown to customers on the configurator." />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Base price</label>
            <input required type="number" value={basePrice} onChange={(e) => setBasePrice(e.target.value)}
                   className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 outline-none" />
          </div>
          <button type="submit" disabled={savingBasics}
                  className="bg-red-600 hover:bg-red-700 text-white font-bold px-6 py-3 rounded-lg transition-colors disabled:bg-gray-400">
            {carId === null ? (savingBasics ? 'Creating...' : 'Create Car & Continue') : (savingBasics ? 'Saving...' : 'Save Changes')}
          </button>
        </form>
      )}

      {tab === 'trims' && (
        <div>
          <form onSubmit={handleAddTrim} className="flex items-end gap-3 mb-6 p-4 bg-gray-50 rounded-lg border border-gray-200">
            <div>
              <label className="block text-xs text-gray-500 mb-1">Trim name</label>
              <input required value={trimName} onChange={(e) => setTrimName(e.target.value)}
                     className="p-2.5 border border-gray-300 rounded-md" placeholder="Sport" />
            </div>
            <div>
              <label className="block text-xs text-gray-500 mb-1">Additional cost</label>
              <input type="number" value={trimCost} onChange={(e) => setTrimCost(e.target.value)}
                     className="p-2.5 border border-gray-300 rounded-md w-32" />
            </div>
            <button type="submit" className="bg-zinc-900 hover:bg-zinc-700 text-white font-bold px-5 py-2.5 rounded-md">
              + Add Trim
            </button>
          </form>

          {trims.length === 0 ? (
            <p className="text-gray-400 italic">No trims yet.</p>
          ) : (
            <div className="space-y-2">
              {trims.map((t) => (
                <div key={t.id} className="p-3 border border-gray-200 rounded-lg flex justify-between items-center">
                  <span className="font-bold text-gray-900">{t.name}</span>
                  <span className="text-gray-600">{t.additional_cost > 0 ? `+$${t.additional_cost.toLocaleString()}` : 'Included'}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {tab === 'options' && (
        <div className="space-y-8">
          {trims.length === 0 ? (
            <p className="text-gray-400 italic">Add at least one trim first.</p>
          ) : (
            trims.map((trim) => (
              <div key={trim.id}>
                <h3 className="text-lg font-bold text-zinc-900 mb-3">{trim.name}</h3>

                <div className="grid grid-cols-2 md:grid-cols-3 gap-2 mb-3">
                  {catalogOptions.map((opt) => {
                    const linked = (linkedOptions[trim.id] ?? []).includes(opt.id);
                    return (
                      <label key={opt.id} className={`flex items-center gap-2 p-2.5 border rounded-md text-sm ${linked ? 'border-red-600 bg-red-50' : 'border-gray-200 cursor-pointer hover:border-gray-300'}`}>
                        <input type="checkbox" checked={linked} onChange={() => toggleOptionLink(trim.id, opt.id, linked)} />
                        {opt.hex_code && <span className="w-3 h-3 rounded-full inline-block border" style={{ backgroundColor: opt.hex_code }} />}
                        {opt.name} <span className="text-gray-400">(+${opt.base_price.toLocaleString()})</span>
                      </label>
                    );
                  })}
                </div>

                <NewOptionForm categories={catalogCategories} onSubmit={(data) => handleCreateOption(trim.id, data)} />
              </div>
            ))
          )}
        </div>
      )}

      {tab === 'photos' && (
        <div>
          <div className="mb-6">
            <label className="block text-sm font-medium text-gray-700 mb-2">Add photos</label>
            <input type="file" accept="image/*" multiple onChange={handleFilesSelected} />
          </div>

          {pending.length > 0 && (
            <div className="space-y-3 mb-8">
              {pending.map((p, idx) => (
                <div key={idx} className="flex flex-wrap items-end gap-3 p-3 bg-gray-50 rounded-lg border border-gray-200">
                  <span className="text-sm font-medium text-gray-700 w-40 truncate">{p.file.name}</span>
                  <div>
                    <label className="block text-xs text-gray-500 mb-1">Angle</label>
                    <select value={p.angle} onChange={(e) => updatePending(idx, 'angle', e.target.value)} className="p-2 text-sm border border-gray-300 rounded-md">
                      {ANGLES.map((a) => <option key={a} value={a}>{a}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs text-gray-500 mb-1">Trim</label>
                    <select value={p.trimId} onChange={(e) => updatePending(idx, 'trimId', e.target.value)} className="p-2 text-sm border border-gray-300 rounded-md">
                      <option value="">All trims</option>
                      {trims.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs text-gray-500 mb-1">Color / option</label>
                    <select value={p.optionId} onChange={(e) => updatePending(idx, 'optionId', e.target.value)} className="p-2 text-sm border border-gray-300 rounded-md">
                      <option value="">No color</option>
                      {carColorOptions.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
                    </select>
                  </div>
                  <button onClick={() => uploadPending(idx)} className="bg-red-600 hover:bg-red-700 text-white text-sm font-bold px-4 py-2 rounded-md">
                    Upload
                  </button>
                </div>
              ))}
            </div>
          )}

          {images.length === 0 ? (
            <p className="text-gray-400 italic">No photos uploaded yet.</p>
          ) : (
            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4">
              {images.map((img) => (
                <div key={img.id} className="border border-gray-200 rounded-lg overflow-hidden">
                  <img src={`/api/cars/images/${img.id}`} alt={img.angle} className="w-full aspect-video object-cover" />
                  <div className="p-2 text-xs text-gray-500 space-y-1.5">
                    <div className="font-semibold text-gray-700">{img.angle}</div>

                    {editingImageId === img.id ? (
                      <>
                        <select value={editDraft.trimId} onChange={(e) => setEditDraft((d) => ({ ...d, trimId: e.target.value }))}
                                className="w-full p-1.5 text-xs border border-gray-300 rounded-md">
                          <option value="">All trims</option>
                          {trims.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
                        </select>
                        <select value={editDraft.optionId} onChange={(e) => setEditDraft((d) => ({ ...d, optionId: e.target.value }))}
                                className="w-full p-1.5 text-xs border border-gray-300 rounded-md">
                          <option value="">No color</option>
                          {carColorOptions.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
                        </select>
                        <div className="flex gap-2 pt-0.5">
                          <button onClick={() => saveImageEdit(img.id)} className="flex-1 bg-red-600 hover:bg-red-700 text-white font-bold py-1 rounded">
                            Save
                          </button>
                          <button onClick={() => setEditingImageId(null)} className="flex-1 bg-gray-200 hover:bg-gray-300 text-gray-800 font-bold py-1 rounded">
                            Cancel
                          </button>
                        </div>
                      </>
                    ) : (
                      <>
                        <div>{trimName_(img.trim_id)} · {optionName(img.option_id)}</div>
                        <div className="flex gap-3 pt-0.5">
                          <button onClick={() => startEditImage(img)} className="font-semibold text-gray-600 hover:text-red-600">
                            Edit
                          </button>
                          <button onClick={() => deleteImage(img.id)} className="font-semibold text-gray-600 hover:text-red-600">
                            Delete
                          </button>
                        </div>
                      </>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
