import { useCallback, useEffect, useState } from "react";
import {
  createReason,
  createWaste,
  deleteReason,
  deleteWaste,
  getIngredients,
  getReasons,
  getRestaurants,
  getWaste,
} from "../api";
import IngredientPicker from "../components/IngredientPicker";
import IngredientForm from "../components/IngredientForm";
import RecentEntries from "../components/RecentEntries";
import { MAX_ENTRY_KG, formatKg, formatMoney, toKg, todayISO } from "../utils";
import { Link } from "react-router-dom";
import { useLoggedIn } from "../auth";

const RESTAURANT_KEY = "waste-tracker:restaurantId";
const QUICK_AMOUNTS = { kg: [0.5, 1, 2, 5], g: [100, 250, 500], pcs: [1, 5, 10] };

// "expired" -> "Expired". Reasons the staff typed themselves are shown as typed.
const reasonText = (r) => r.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());
const BUILT_IN_REASONS = ["expired", "old", "other"];

function savedRestaurantId() {
  try {
    return Number(localStorage.getItem(RESTAURANT_KEY)) || null;
  } catch {
    return null;
  }
}

export default function EntryPage() {
  const [restaurants, setRestaurants] = useState([]);
  const [ingredients, setIngredients] = useState([]);
  const [reasons, setReasons] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [addingIngredient, setAddingIngredient] = useState(false);
  const [addingReason, setAddingReason] = useState(false);
  const [newReason, setNewReason] = useState("");
  const loggedIn = useLoggedIn();

  const [restaurantId, setRestaurantId] = useState(null);
  const [ingredient, setIngredient] = useState(null);
  const [amount, setAmount] = useState("");
  const [unit, setUnit] = useState("kg");
  const [reason, setReason] = useState("");
  const [note, setNote] = useState("");
  const [date, setDate] = useState(todayISO());

  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState("");
  const [saved, setSaved] = useState(null); // { id, text } of the last saved entry
  const [entries, setEntries] = useState([]);

  // Load the lists the form needs
  useEffect(() => {
    Promise.all([getRestaurants(), getIngredients(), getReasons()])
      .then(([restaurantList, ingredientList, reasonList]) => {
        setRestaurants(restaurantList);
        setIngredients(ingredientList);
        setReasons(reasonList);
        const remembered = savedRestaurantId();
        const valid = restaurantList.some((r) => r.id === remembered);
        setRestaurantId(valid ? remembered : restaurantList[0]?.id ?? null);
      })
      .catch((err) => setLoadError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const refreshEntries = useCallback(async () => {
    if (!restaurantId) return;
    try {
      setEntries(await getWaste({ restaurant_id: restaurantId, date_from: date, date_to: date, limit: 100 }));
    } catch {
      // The list is a convenience; the form still works without it
    }
  }, [restaurantId, date]);

  useEffect(() => {
    refreshEntries();
  }, [refreshEntries]);

  const quantityKg = ingredient ? toKg(amount, unit, ingredient.grams_per_piece) : null;
  const cost = quantityKg !== null ? quantityKg * ingredient.price_per_kg : null;
  const tooLarge = quantityKg !== null && quantityKg > MAX_ENTRY_KG;
  const canSubmit = Boolean(restaurantId && ingredient && quantityKg !== null && !tooLarge && reason && !submitting);

  const handleRestaurantChange = (id) => {
    setRestaurantId(id);
    setSaved(null);
    try {
      localStorage.setItem(RESTAURANT_KEY, String(id));
    } catch {
      // ignore: remembering the restaurant is optional
    }
  };

  const handleIngredientSelect = (selected) => {
    setIngredient(selected);
    // Pieces only work for ingredients with a known piece weight
    if (selected && unit === "pcs" && !selected.grams_per_piece) setUnit("kg");
  };

  // A new ingredient (for example a price looked up on the supplier's site) is saved for good
  const handleIngredientAdded = (added) => {
    setIngredients((list) => [...list, added].sort((a, b) => a.name.localeCompare(b.name, "fi")));
    setIngredient(added);
    setAddingIngredient(false);
  };

  async function handleSubmit(e) {
    e.preventDefault();
    if (!canSubmit) return;

    setSubmitting(true);
    setFormError("");
    try {
      const entry = await createWaste({
        restaurant_id: restaurantId,
        ingredient_id: ingredient.id,
        amount: Number(amount),
        unit,
        reason,
        note: note.trim() || null,
        waste_date: date,
      });
      setSaved({
        id: entry.id,
        text: `${entry.ingredient_name}: ${formatKg(entry.quantity_kg)} = ${formatMoney(entry.cost)}`,
      });
      // Ready for the next entry: keep restaurant, date and unit
      setIngredient(null);
      setAmount("");
      setReason("");
      setNote("");
      await refreshEntries();
    } catch (err) {
      setSaved(null);
      setFormError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleAddReason() {
    const name = newReason.trim();
    if (!name) return;
    try {
      const added = await createReason(name);
      setReasons(await getReasons());
      setReason(added.name);
      setNewReason("");
      setAddingReason(false);
      setFormError("");
    } catch (err) {
      setFormError(err.message);
    }
  }

  async function handleDeleteReason(name) {
    if (!window.confirm(`Delete the reason "${name}"? Old entries that used it keep it.`)) return;
    try {
      await deleteReason(name);
      setReasons((list) => list.filter((r) => r !== name));
      if (reason === name) setReason("");
      setFormError("");
    } catch (err) {
      setFormError(err.message);
    }
  }

  async function handleUndo() {
    if (!saved) return;
    try {
      await deleteWaste(saved.id);
      setSaved(null);
      await refreshEntries();
    } catch (err) {
      setFormError(err.message);
    }
  }

  async function handleDelete(entry) {
    if (!window.confirm(`Delete ${entry.ingredient_name} (${formatMoney(entry.cost)})?`)) return;
    try {
      await deleteWaste(entry.id);
      if (saved?.id === entry.id) setSaved(null);
      await refreshEntries();
    } catch (err) {
      setFormError(err.message);
    }
  }

  if (loading) return <p className="muted">Loading...</p>;
  if (loadError) return <p className="banner error">{loadError}</p>;

  return (
    <div className="entry-layout">
      <form className="card" onSubmit={handleSubmit}>
        <h1>Enter waste</h1>

        <label className="field">
          <span className="label">Restaurant</span>
          <select className="input" value={restaurantId ?? ""} onChange={(e) => handleRestaurantChange(Number(e.target.value))}>
            {restaurants.map((r) => (
              <option key={r.id} value={r.id}>
                {r.name}
              </option>
            ))}
          </select>
        </label>

        <div className="field">
          <span className="label">Ingredient</span>
          <IngredientPicker ingredients={ingredients} selected={ingredient} onSelect={handleIngredientSelect} />
          {!loggedIn ? (
            <p className="muted add-ingredient-box">
              Ingredient missing? A manager can add it on the <Link to="/manage">Manage</Link> page.
            </p>
          ) : addingIngredient ? (
            <div className="inline-panel">
              <IngredientForm
                categories={[...new Set(ingredients.map((i) => i.category))]}
                onSaved={handleIngredientAdded}
                onCancel={() => setAddingIngredient(false)}
              />
            </div>
          ) : (
            <button type="button" className="btn-ghost add-ingredient-box" onClick={() => setAddingIngredient(true)}>
              Can't find it? Add a new ingredient
            </button>
          )}
        </div>

        <div className="field">
          <span className="label">Amount</span>
          <div className="amount-row">
            <input
              className="input amount-input"
              type="number"
              inputMode="decimal"
              min="0"
              step="any"
              placeholder="0"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
            />
            <div className="segmented">
              {["kg", "g", "pcs"].map((u) => (
                <button
                  type="button"
                  key={u}
                  className={unit === u ? "seg active" : "seg"}
                  disabled={u === "pcs" && !ingredient?.grams_per_piece}
                  onClick={() => setUnit(u)}
                >
                  {u}
                </button>
              ))}
            </div>
          </div>
          <div className="quick">
            {QUICK_AMOUNTS[unit].map((value) => (
              <button type="button" className="chip" key={value} onClick={() => setAmount(String(value))}>
                {value} {unit}
              </button>
            ))}
          </div>
        </div>

        {ingredient && quantityKg !== null && (
          <div className={tooLarge ? "preview warn" : "preview"}>
            {tooLarge ? (
              <>That's more than {MAX_ENTRY_KG} kg. Please check the amount.</>
            ) : (
              <>
                {formatKg(quantityKg)} × {formatMoney(ingredient.price_per_kg)}/kg = <strong>{formatMoney(cost)}</strong>
              </>
            )}
          </div>
        )}

        <div className="field">
          <span className="label">Reason</span>
          <div className="pills">
            {reasons.map((r) => {
              const deletable = loggedIn && !BUILT_IN_REASONS.includes(r);
              return (
                <span key={r} className="pill-wrap">
                  <button type="button" className={reason === r ? "pill active" : "pill"} onClick={() => setReason(r)}>
                    {reasonText(r)}
                  </button>
                  {deletable && (
                    <button
                      type="button"
                      className="pill-delete"
                      aria-label={`Delete reason ${r}`}
                      title="Delete this reason"
                      onClick={() => handleDeleteReason(r)}
                    >
                      ×
                    </button>
                  )}
                </span>
              );
            })}
            {!addingReason && (
              <button type="button" className="pill" onClick={() => setAddingReason(true)}>
                + Add reason
              </button>
            )}
          </div>
          {addingReason && (
            <div className="inline-panel">
              <input
                className="input"
                maxLength={30}
                autoFocus
                placeholder="New reason, e.g. Dropped"
                value={newReason}
                onChange={(e) => setNewReason(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault(); // Enter must not save the whole waste form
                    handleAddReason();
                  }
                }}
              />
              <div className="form-actions">
                <button type="button" className="btn-primary small" onClick={handleAddReason} disabled={!newReason.trim()}>
                  Add
                </button>
                <button
                  type="button"
                  className="btn-ghost"
                  onClick={() => {
                    setAddingReason(false);
                    setNewReason("");
                  }}
                >
                  Cancel
                </button>
              </div>
            </div>
          )}
        </div>

        <div className="row">
          <label className="field">
            <span className="label">Date</span>
            <input
              className="input"
              type="date"
              max={todayISO()}
              value={date}
              onChange={(e) => setDate(e.target.value || todayISO())}
            />
          </label>
          <label className="field grow">
            <span className="label">Note (optional)</span>
            <input className="input" maxLength={200} value={note} onChange={(e) => setNote(e.target.value)} />
          </label>
        </div>

        {formError && <p className="banner error">{formError}</p>}
        {saved && (
          <p className="banner success">
            <span>Saved: {saved.text}</span>
            <button type="button" className="btn-ghost" onClick={handleUndo}>
              Undo
            </button>
          </p>
        )}

        <button type="submit" className="btn-primary" disabled={!canSubmit}>
          {submitting ? "Saving..." : "Save waste"}
        </button>
      </form>

      <RecentEntries entries={entries} onDelete={handleDelete} dateLabel={date === todayISO() ? "today" : date} />
    </div>
  );
}