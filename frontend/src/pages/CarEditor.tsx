import { useState, useEffect, useRef } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { apiFetch } from '../utils/apiFetch';

type Tab = 'basics' | 'trims' | 'options' | 'rules' | 'photos';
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

interface RuleInfo {
  id: number;
  rule_type: 'REQUIRES' | 'EXCLUDES';
  trigger_option: { id: number; name: string };
  dependent_option: { id: number; name: string };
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

// Standalone form for adding a brand-new option to the global catalog —
// linking it to specific trims happens separately via the checkboxes below,
// so this form doesn't need to know which trim (if any) triggered it.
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

  // Category decides whether this option is a color at all — driven by the
  // real backend category (ui_type: 'color_hex', e.g. "Paint"), not a guess.
  const selectedCategory = categories.find((c) => String(c.id) === categoryId);
  const isColorCategory = selectedCategory?.ui_type === 'color_hex';

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name || !categoryId) return;
    setSubmitting(true);
    try {
      // hex_code is only sent for color categories — the color picker always
      // has a valid value, making a "color without a color" (like the old
      // Yellow-via-text-field bug) structurally impossible.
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
          {submitting ? 'Adding...' : 'Add to catalog'}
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
  const [editingTrimId, setEditingTrimId] = useState<number | null>(null);
  const [trimDraft, setTrimDraft] = useState<{ name: string; additional_cost: string }>({ name: '', additional_cost: '0' });

  // Options + categories catalog
  const [catalogOptions, setCatalogOptions] = useState<CatalogOption[]>([]);
  const [catalogCategories, setCatalogCategories] = useState<CatalogCategory[]>([]);
  const [catalogLoaded, setCatalogLoaded] = useState(false);
  const [linkedOptions, setLinkedOptions] = useState<Record<number, number[]>>({});
  const [editingOptionId, setEditingOptionId] = useState<number | null>(null);
  const [optionDraft, setOptionDraft] = useState<{ name: string; base_price: string; hex_code: string; file: File | null }>({ name: '', base_price: '0', hex_code: '', file: null });
  const [editingCategoryId, setEditingCategoryId] = useState<number | null>(null);
  const [categoryDraft, setCategoryDraft] = useState<{ name: string; ui_type: string }>({ name: '', ui_type: '' });
  const [newCategoryName, setNewCategoryName] = useState('');
  const [newCategoryUiType, setNewCategoryUiType] = useState('');

  // Rules
  const [rules, setRules] = useState<RuleInfo[]>([]);
  const [rulesLoaded, setRulesLoaded] = useState(false);
  const [newRuleTrigger, setNewRuleTrigger] = useState('');
  const [newRuleDependent, setNewRuleDependent] = useState('');
  const [newRuleType, setNewRuleType] = useState<'REQUIRES' | 'EXCLUDES'>('REQUIRES');

  // Photos
  const [images, setImages] = useState<ImageInfo[]>([]);
  const [pending, setPending] = useState<PendingUpload[]>([]);
  const [editingImageId, setEditingImageId] = useState<number | null>(null);
  const [editDraft, setEditDraft] = useState<{ trimId: string; optionId: string }>({ trimId: '', optionId: '' });

  // Loading an existing car in edit mode — every tab is unlocked right away,
  // unlike create mode where tabs unlock progressively as the car gets an id.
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

  // Options/categories catalog — lazy, loaded once on first visit to either
  // "options" (linking + catalog management) or "rules" (needs option names
  // for the trigger/dependent pickers) tab.
  useEffect(() => {
    if ((tab !== 'options' && tab !== 'rules') || catalogLoaded) return;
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

  // Compatibility rules for this car — lazy, loaded once on first visit to "rules".
  useEffect(() => {
    if (tab !== 'rules' || rulesLoaded || !carId) return;
    const loadRules = async () => {
      try {
        const res = await apiFetch(`/api/cars/${carId}/rules`);
        if (res.ok) setRules(await res.json());
      } catch (error) {
        console.error('Failed to load rules', error);
      } finally {
        setRulesLoaded(true);
      }
    };
    loadRules();
  }, [tab, rulesLoaded, carId]);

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
        // Move to the "real" URL with the actual car_id (instead of /new) —
        // otherwise reloading/sharing a link to the freshly created car is
        // impossible. This re-mounts CarEditor in edit mode, which loads the
        // freshly created data itself.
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

  const startEditTrim = (t: TrimInfo) => {
    setEditingTrimId(t.id);
    setTrimDraft({ name: t.name, additional_cost: String(t.additional_cost) });
  };

  const saveTrimEdit = async (trimId: number) => {
    const res = await apiFetch(`/api/cars/trims/${trimId}`, {
      method: 'PATCH',
      body: { name: trimDraft.name, additional_cost: Number(trimDraft.additional_cost) },
    });
    if (res.ok) {
      setTrims((prev) => prev.map((t) => (t.id === trimId ? { ...t, name: trimDraft.name, additional_cost: Number(trimDraft.additional_cost) } : t)));
      setEditingTrimId(null);
    } else {
      alert('Failed to update trim');
    }
  };

  const deleteTrim = async (trimId: number) => {
    if (!window.confirm('Delete this trim? This cannot be undone.')) return;
    const res = await apiFetch(`/api/cars/trims/${trimId}`, { method: 'DELETE' });
    if (res.ok) {
      setTrims((prev) => prev.filter((t) => t.id !== trimId));
      setLinkedOptions((prev) => {
        const next = { ...prev };
        delete next[trimId];
        return next;
      });
      // Backend falls photos tagged to this trim back to "all trims" instead
      // of blocking the delete — mirror that locally.
      setImages((prev) => prev.map((img) => (img.trim_id === trimId ? { ...img, trim_id: null } : img)));
    } else {
      const data = await res.json().catch(() => null);
      // Most common cause: this trim already has real orders against it.
      alert(data?.error ?? 'Failed to delete trim');
    }
  };

  const moveTrim = async (index: number, direction: -1 | 1) => {
    const target = index + direction;
    if (!carId || target < 0 || target >= trims.length) return;
    const reordered = [...trims];
    [reordered[index], reordered[target]] = [reordered[target], reordered[index]];
    const res = await apiFetch(`/api/cars/${carId}/trims/reorder`, {
      method: 'PATCH',
      body: { order: reordered.map((t) => t.id) },
    });
    if (res.ok) setTrims(reordered);
    else alert('Failed to reorder trims');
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
  };

  const startEditOption = (o: CatalogOption) => {
    setEditingOptionId(o.id);
    setOptionDraft({ name: o.name, base_price: String(o.base_price), hex_code: o.hex_code ?? '', file: null });
  };

  const saveOptionEdit = async (optionId: number) => {
    const formData = new FormData();
    formData.append('name', optionDraft.name);
    formData.append('base_price', optionDraft.base_price);
    if (optionDraft.hex_code) formData.append('hex_code', optionDraft.hex_code);
    if (optionDraft.file) formData.append('file', optionDraft.file);

    const res = await apiFetch(`/api/options/${optionId}`, { method: 'PATCH', body: formData });
    if (!res.ok) { alert('Failed to update option'); return; }

    if (optionDraft.file) {
      // The backend doesn't echo back the new visual_asset_url — reload the
      // catalog so the fresh swatch photo actually shows up instead of
      // guessing the filename-derived URL on the client.
      const catRes = await apiFetch('/api/options');
      if (catRes.ok) setCatalogOptions(await catRes.json());
    } else {
      setCatalogOptions((prev) => prev.map((o) => (o.id === optionId
        ? { ...o, name: optionDraft.name, base_price: Number(optionDraft.base_price), hex_code: optionDraft.hex_code || o.hex_code }
        : o)));
    }
    setEditingOptionId(null);
  };

  const deleteOption = async (optionId: number) => {
    if (!window.confirm('Delete this option? This removes it from every trim, rule and photo tag that references it.')) return;
    const res = await apiFetch(`/api/options/${optionId}`, { method: 'DELETE' });
    if (res.ok) {
      setCatalogOptions((prev) => prev.filter((o) => o.id !== optionId));
      setLinkedOptions((prev) => {
        const next: Record<number, number[]> = {};
        Object.entries(prev).forEach(([trimId, ids]) => { next[Number(trimId)] = ids.filter((id) => id !== optionId); });
        return next;
      });
      setImages((prev) => prev.map((img) => (img.option_id === optionId ? { ...img, option_id: null } : img)));
      setRules((prev) => prev.filter((r) => r.trigger_option.id !== optionId && r.dependent_option.id !== optionId));
    } else {
      const data = await res.json().catch(() => null);
      // Most common cause: this option is used in existing orders.
      alert(data?.error ?? 'Failed to delete option');
    }
  };

  const moveOption = async (index: number, direction: -1 | 1) => {
    const target = index + direction;
    if (target < 0 || target >= catalogOptions.length) return;
    const reordered = [...catalogOptions];
    [reordered[index], reordered[target]] = [reordered[target], reordered[index]];
    const res = await apiFetch('/api/options/reorder', {
      method: 'PATCH',
      body: { order: reordered.map((o) => o.id) },
    });
    if (res.ok) setCatalogOptions(reordered);
    else alert('Failed to reorder options');
  };

  const handleCreateCategory = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newCategoryName) return;
    const res = await apiFetch('/api/options/categories', {
      method: 'POST',
      body: { name: newCategoryName, ui_type: newCategoryUiType },
    });
    if (res.ok) {
      const data = await res.json();
      setCatalogCategories((prev) => [...prev, { id: data.category_id, name: newCategoryName, ui_type: newCategoryUiType }]);
      setNewCategoryName(''); setNewCategoryUiType('');
    } else {
      alert('Failed to create category');
    }
  };

  const startEditCategory = (c: CatalogCategory) => {
    setEditingCategoryId(c.id);
    setCategoryDraft({ name: c.name, ui_type: c.ui_type });
  };

  const saveCategoryEdit = async (categoryId: number) => {
    const res = await apiFetch(`/api/options/categories/${categoryId}`, {
      method: 'PATCH',
      body: { name: categoryDraft.name, ui_type: categoryDraft.ui_type },
    });
    if (res.ok) {
      setCatalogCategories((prev) => prev.map((c) => (c.id === categoryId ? { ...c, ...categoryDraft } : c)));
      setEditingCategoryId(null);
    } else {
      alert('Failed to update category');
    }
  };

  const deleteCategory = async (categoryId: number) => {
    if (!window.confirm('Delete this category?')) return;
    const res = await apiFetch(`/api/options/categories/${categoryId}`, { method: 'DELETE' });
    if (res.ok) {
      setCatalogCategories((prev) => prev.filter((c) => c.id !== categoryId));
    } else {
      const data = await res.json().catch(() => null);
      // Most common cause: this category still has options assigned to it.
      alert(data?.error ?? 'Failed to delete category');
    }
  };

  const handleCreateRule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!carId || !newRuleTrigger || !newRuleDependent) return;
    if (newRuleTrigger === newRuleDependent) { alert('An option cannot require or exclude itself'); return; }

    const res = await apiFetch(`/api/cars/${carId}/rules`, {
      method: 'POST',
      body: { trigger_option_id: Number(newRuleTrigger), dependent_option_id: Number(newRuleDependent), rule_type: newRuleType },
    });
    if (res.ok) {
      const data = await res.json();
      const trigger = catalogOptions.find((o) => o.id === Number(newRuleTrigger));
      const dependent = catalogOptions.find((o) => o.id === Number(newRuleDependent));
      setRules((prev) => [...prev, {
        id: data.rule_id, rule_type: newRuleType,
        trigger_option: { id: Number(newRuleTrigger), name: trigger?.name ?? `Option #${newRuleTrigger}` },
        dependent_option: { id: Number(newRuleDependent), name: dependent?.name ?? `Option #${newRuleDependent}` },
      }]);
      setNewRuleTrigger(''); setNewRuleDependent('');
    } else {
      const data = await res.json().catch(() => null);
      alert(data?.error ?? 'Failed to create rule');
    }
  };

  const deleteRule = async (ruleId: number) => {
    const res = await apiFetch(`/api/rules/${ruleId}`, { method: 'DELETE' });
    if (res.ok) setRules((prev) => prev.filter((r) => r.id !== ruleId));
    else alert('Failed to delete rule');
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

  // Only options actually linked to at least one trim of this car — not the
  // whole global catalog (otherwise the dropdowns fill up with colors/options
  // from other cars that don't even apply here).
  const allLinkedOptionIds = new Set(Object.values(linkedOptions).flat());
  const carOptions = catalogOptions.filter((o) => allLinkedOptionIds.has(o.id));
  const carColorOptions = carOptions.filter((o) => o.hex_code);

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
          <p className="text-gray-500">Basics, trims, options, rules and photo gallery — all in one place.</p>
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
        {(['basics', 'trims', 'options', 'rules', 'photos'] as Tab[]).map((t) => (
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
              {trims.map((t, idx) => (
                <div key={t.id} className="p-3 border border-gray-200 rounded-lg flex justify-between items-center">
                  {editingTrimId === t.id ? (
                    <>
                      <div className="flex gap-2 flex-1">
                        <input value={trimDraft.name} onChange={(e) => setTrimDraft((d) => ({ ...d, name: e.target.value }))}
                               className="p-1.5 text-sm border border-gray-300 rounded-md flex-1" />
                        <input type="number" value={trimDraft.additional_cost} onChange={(e) => setTrimDraft((d) => ({ ...d, additional_cost: e.target.value }))}
                               className="p-1.5 text-sm border border-gray-300 rounded-md w-32" />
                      </div>
                      <div className="flex gap-3 ml-3">
                        <button onClick={() => saveTrimEdit(t.id)} className="text-sm font-bold text-red-600 hover:text-red-700">Save</button>
                        <button onClick={() => setEditingTrimId(null)} className="text-sm font-bold text-gray-500 hover:text-gray-700">Cancel</button>
                      </div>
                    </>
                  ) : (
                    <>
                      <span className="font-bold text-gray-900">{t.name}</span>
                      <div className="flex items-center gap-4">
                        <span className="text-gray-600">{t.additional_cost > 0 ? `+$${t.additional_cost.toLocaleString()}` : 'Included'}</span>
                        <div className="flex items-center gap-1.5">
                          <button onClick={() => moveTrim(idx, -1)} disabled={idx === 0}
                                  className="text-gray-400 hover:text-gray-900 disabled:opacity-30 disabled:hover:text-gray-400 px-1">↑</button>
                          <button onClick={() => moveTrim(idx, 1)} disabled={idx === trims.length - 1}
                                  className="text-gray-400 hover:text-gray-900 disabled:opacity-30 disabled:hover:text-gray-400 px-1">↓</button>
                        </div>
                        <button onClick={() => startEditTrim(t)} className="text-sm font-semibold text-gray-600 hover:text-red-600">Edit</button>
                        <button onClick={() => deleteTrim(t.id)} className="text-sm font-semibold text-gray-600 hover:text-red-600">Delete</button>
                      </div>
                    </>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {tab === 'options' && (
        <div className="space-y-10">
          <div>
            <h3 className="text-lg font-bold text-zinc-900 mb-3">Categories</h3>
            {catalogCategories.length > 0 && (
              <div className="space-y-2 mb-3">
                {catalogCategories.map((c) => (
                  <div key={c.id} className="p-3 border border-gray-200 rounded-lg flex justify-between items-center">
                    {editingCategoryId === c.id ? (
                      <>
                        <div className="flex gap-2 flex-1">
                          <input value={categoryDraft.name} onChange={(e) => setCategoryDraft((d) => ({ ...d, name: e.target.value }))}
                                 className="p-1.5 text-sm border border-gray-300 rounded-md flex-1" />
                          <input value={categoryDraft.ui_type} onChange={(e) => setCategoryDraft((d) => ({ ...d, ui_type: e.target.value }))}
                                 placeholder="ui_type (e.g. color_hex)" className="p-1.5 text-sm border border-gray-300 rounded-md w-44" />
                        </div>
                        <div className="flex gap-3 ml-3">
                          <button onClick={() => saveCategoryEdit(c.id)} className="text-sm font-bold text-red-600 hover:text-red-700">Save</button>
                          <button onClick={() => setEditingCategoryId(null)} className="text-sm font-bold text-gray-500 hover:text-gray-700">Cancel</button>
                        </div>
                      </>
                    ) : (
                      <>
                        <span><span className="font-bold text-gray-900">{c.name}</span> <span className="text-gray-400 text-sm">({c.ui_type || 'default'})</span></span>
                        <div className="flex gap-3">
                          <button onClick={() => startEditCategory(c)} className="text-sm font-semibold text-gray-600 hover:text-red-600">Edit</button>
                          <button onClick={() => deleteCategory(c.id)} className="text-sm font-semibold text-gray-600 hover:text-red-600">Delete</button>
                        </div>
                      </>
                    )}
                  </div>
                ))}
              </div>
            )}
            <form onSubmit={handleCreateCategory} className="flex items-end gap-2 p-3 bg-gray-50 rounded-lg border border-gray-200">
              <div>
                <label className="block text-xs text-gray-500 mb-1">New category name</label>
                <input value={newCategoryName} onChange={(e) => setNewCategoryName(e.target.value)}
                       className="p-2 text-sm border border-gray-300 rounded-md" placeholder="e.g. Wheels" />
              </div>
              <div>
                <label className="block text-xs text-gray-500 mb-1">ui_type</label>
                <input value={newCategoryUiType} onChange={(e) => setNewCategoryUiType(e.target.value)}
                       className="p-2 text-sm border border-gray-300 rounded-md" placeholder="color_hex / hidden / ..." />
              </div>
              <button type="submit" disabled={!newCategoryName}
                      className="bg-zinc-900 hover:bg-zinc-700 text-white text-sm font-bold px-4 py-2 rounded-md disabled:bg-gray-300">
                + Add Category
              </button>
            </form>
          </div>

          <div>
            <h3 className="text-lg font-bold text-zinc-900 mb-3">Options catalog</h3>
            {catalogOptions.length > 0 && (
              <div className="space-y-2 mb-3">
                {catalogOptions.map((opt, idx) => (
                  <div key={opt.id} className="p-3 border border-gray-200 rounded-lg flex justify-between items-center">
                    {editingOptionId === opt.id ? (
                      <>
                        <div className="flex flex-wrap gap-2 flex-1 items-center">
                          <input value={optionDraft.name} onChange={(e) => setOptionDraft((d) => ({ ...d, name: e.target.value }))}
                                 className="p-1.5 text-sm border border-gray-300 rounded-md w-32" />
                          <input type="number" value={optionDraft.base_price} onChange={(e) => setOptionDraft((d) => ({ ...d, base_price: e.target.value }))}
                                 className="p-1.5 text-sm border border-gray-300 rounded-md w-24" />
                          {opt.hex_code !== null && (
                            <input type="color" value={optionDraft.hex_code || '#ffffff'} onChange={(e) => setOptionDraft((d) => ({ ...d, hex_code: e.target.value }))}
                                   className="h-8 w-12 p-1 border border-gray-300 rounded-md cursor-pointer" />
                          )}
                          <input type="file" accept="image/*" onChange={(e) => setOptionDraft((d) => ({ ...d, file: e.target.files?.[0] ?? null }))}
                                 className="text-xs w-40" />
                        </div>
                        <div className="flex gap-3 ml-3">
                          <button onClick={() => saveOptionEdit(opt.id)} className="text-sm font-bold text-red-600 hover:text-red-700">Save</button>
                          <button onClick={() => setEditingOptionId(null)} className="text-sm font-bold text-gray-500 hover:text-gray-700">Cancel</button>
                        </div>
                      </>
                    ) : (
                      <>
                        <span className="flex items-center gap-2">
                          {opt.hex_code && <span className="w-3 h-3 rounded-full inline-block border" style={{ backgroundColor: opt.hex_code }} />}
                          <span className="font-bold text-gray-900">{opt.name}</span>
                          <span className="text-gray-400 text-sm">(+${opt.base_price.toLocaleString()})</span>
                        </span>
                        <div className="flex items-center gap-4">
                          <div className="flex items-center gap-1.5">
                            <button onClick={() => moveOption(idx, -1)} disabled={idx === 0}
                                    className="text-gray-400 hover:text-gray-900 disabled:opacity-30 disabled:hover:text-gray-400 px-1">↑</button>
                            <button onClick={() => moveOption(idx, 1)} disabled={idx === catalogOptions.length - 1}
                                    className="text-gray-400 hover:text-gray-900 disabled:opacity-30 disabled:hover:text-gray-400 px-1">↓</button>
                          </div>
                          <button onClick={() => startEditOption(opt)} className="text-sm font-semibold text-gray-600 hover:text-red-600">Edit</button>
                          <button onClick={() => deleteOption(opt.id)} className="text-sm font-semibold text-gray-600 hover:text-red-600">Delete</button>
                        </div>
                      </>
                    )}
                  </div>
                ))}
              </div>
            )}
            <NewOptionForm categories={catalogCategories} onSubmit={handleCreateOption} />
          </div>

          {trims.length === 0 ? (
            <p className="text-gray-400 italic">Add at least one trim to link options to it.</p>
          ) : (
            <div className="space-y-8">
              {trims.map((trim) => (
                <div key={trim.id}>
                  <h3 className="text-lg font-bold text-zinc-900 mb-3">{trim.name} — linked options</h3>
                  {catalogOptions.length === 0 ? (
                    <p className="text-gray-400 italic">Add an option to the catalog above first.</p>
                  ) : (
                    <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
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
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {tab === 'rules' && (
        <div>
          <form onSubmit={handleCreateRule} className="flex flex-wrap items-end gap-3 mb-6 p-4 bg-gray-50 rounded-lg border border-gray-200">
            <div>
              <label className="block text-xs text-gray-500 mb-1">If option</label>
              <select value={newRuleTrigger} onChange={(e) => setNewRuleTrigger(e.target.value)} className="p-2.5 border border-gray-300 rounded-md">
                <option value="">Select...</option>
                {carOptions.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs text-gray-500 mb-1">Rule</label>
              <select value={newRuleType} onChange={(e) => setNewRuleType(e.target.value as 'REQUIRES' | 'EXCLUDES')} className="p-2.5 border border-gray-300 rounded-md">
                <option value="REQUIRES">Requires</option>
                <option value="EXCLUDES">Excludes</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-gray-500 mb-1">Option</label>
              <select value={newRuleDependent} onChange={(e) => setNewRuleDependent(e.target.value)} className="p-2.5 border border-gray-300 rounded-md">
                <option value="">Select...</option>
                {carOptions.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
              </select>
            </div>
            <button type="submit" disabled={!newRuleTrigger || !newRuleDependent}
                    className="bg-zinc-900 hover:bg-zinc-700 text-white font-bold px-5 py-2.5 rounded-md disabled:bg-gray-300">
              + Add Rule
            </button>
          </form>

          {carOptions.length === 0 ? (
            <p className="text-gray-400 italic">Link at least one option to a trim first.</p>
          ) : rules.length === 0 ? (
            <p className="text-gray-400 italic">No rules yet.</p>
          ) : (
            <div className="space-y-2">
              {rules.map((r) => (
                <div key={r.id} className="p-3 border border-gray-200 rounded-lg flex justify-between items-center">
                  <span className="text-sm text-gray-900">
                    <span className="font-bold">{r.trigger_option.name}</span>{' '}
                    <span className={r.rule_type === 'EXCLUDES' ? 'text-red-600 font-semibold' : 'text-green-700 font-semibold'}>
                      {r.rule_type === 'EXCLUDES' ? 'excludes' : 'requires'}
                    </span>{' '}
                    <span className="font-bold">{r.dependent_option.name}</span>
                  </span>
                  <button onClick={() => deleteRule(r.id)} className="text-sm font-semibold text-gray-600 hover:text-red-600">Delete</button>
                </div>
              ))}
            </div>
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
