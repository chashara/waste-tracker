import { useState } from "react";
import { createIngredient, updateIngredient } from "../api";
import { formatMoney } from "../utils";

const DEFAULT_CATEGORIES = ["Meat", "Fish", "Dairy", "Vegetables", "Fruit", "Dry goods", "Bakery", "Other"];
const NEW_CATEGORY = "__new__";

// Used both to add a new ingredient and to edit an existing one (pass `ingredient`).
// It is a div, not a form, because it also appears inside the waste entry form
// and forms can't be nested.
export default function IngredientForm({ ingredient, categories = [], onSaved, onCancel }) {
  const editing = Boolean(ingredient);
  const [name, setName] = useState(ingredient?.name ?? "");
  const [category, setCategory] = useState(ingredient?.category ?? "Other");
  const [newCategory, setNewCategory] = useState(false);
  const [price, setPrice] = useState(ingredient ? String(ingredient.price_per_kg) : "");
  const [priceUnit, setPriceUnit] = useState("kg"); // "kg" or "piece"
  const [grams, setGrams] = useState(ingredient?.grams_per_piece ? String(ingredient.grams_per_piece) : "");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const priceNumber = Number(price.replace(",", "."));
  const gramsNumber = grams.trim() === "" ? null : Number(grams.replace(",", "."));

  // The app stores prices per kg. A price per piece is converted using the piece weight.
  let pricePerKg = null;
  if (price.trim() !== "" && priceNumber > 0) {
    if (priceUnit === "kg") pricePerKg = priceNumber;
    else if (gramsNumber > 0) pricePerKg = Math.round((priceNumber / (gramsNumber / 1000)) * 10000) / 10000;
  }

  const canSave = name.trim() && pricePerKg !== null && (gramsNumber === null || gramsNumber > 0) && !saving;

  async function handleSubmit(e) {
    e.preventDefault();
    if (!canSave) return;
    setSaving(true);
    setError("");
    const payload = {
      name: name.trim(),
      category: category.trim() || "Other",
      price_per_kg: pricePerKg,
      grams_per_piece: gramsNumber,
    };
    try {
      const saved = editing ? await updateIngredient(ingredient.id, payload) : await createIngredient(payload);
      onSaved(saved);
    } catch (err) {
      setError(err.message);
      setSaving(false);
    }
  }

  function handleKeyDown(e) {
    // Enter saves this ingredient instead of submitting the waste form behind it
    if (e.key === "Enter" && e.target.tagName === "INPUT") {
      e.preventDefault();
      handleSubmit(e);
    }
  }

  const categoryOptions = [...new Set([...DEFAULT_CATEGORIES, ...categories, category].filter(Boolean))].sort();

  return (
    <div className="ingredient-form" onKeyDown={handleKeyDown}>
      <div className="row">
        <label className="field grow">
          <span className="label">Name</span>
          <input className="input" value={name} maxLength={100} onChange={(e) => setName(e.target.value)} autoFocus />
        </label>
        <label className="field">
          <span className="label">Category</span>
          {newCategory ? (
            <input
              className="input"
              value={category}
              maxLength={50}
              placeholder="New category"
              onChange={(e) => setCategory(e.target.value)}
              autoFocus
            />
          ) : (
            <select
              className="input"
              value={category}
              onChange={(e) => {
                if (e.target.value === NEW_CATEGORY) {
                  setNewCategory(true);
                  setCategory("");
                } else {
                  setCategory(e.target.value);
                }
              }}
            >
              {categoryOptions.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
              <option value={NEW_CATEGORY}>+ New category...</option>
            </select>
          )}
        </label>
      </div>

      <div className="row">
        <div className="field">
          <span className="label">Price (€)</span>
          <div className="amount-row">
            <input
              className="input amount-input"
              inputMode="decimal"
              placeholder="0,00"
              value={price}
              onChange={(e) => setPrice(e.target.value)}
            />
            <div className="segmented">
              <button type="button" className={priceUnit === "kg" ? "seg active" : "seg"} onClick={() => setPriceUnit("kg")}>
                per kg
              </button>
              <button
                type="button"
                className={priceUnit === "piece" ? "seg active" : "seg"}
                onClick={() => setPriceUnit("piece")}
              >
                per piece
              </button>
            </div>
          </div>
        </div>
        <label className="field">
          <span className="label">Grams per piece{priceUnit === "piece" ? "" : " (optional)"}</span>
          <input
            className="input amount-input"
            inputMode="decimal"
            placeholder="e.g. 100"
            value={grams}
            onChange={(e) => setGrams(e.target.value)}
          />
        </label>
      </div>

      {priceUnit === "piece" && pricePerKg === null && price.trim() !== "" && (
        <p className="muted">Enter the weight of one piece to convert the price to €/kg.</p>
      )}
      {pricePerKg !== null && priceUnit === "piece" && (
        <p className="muted">That is {formatMoney(pricePerKg)} per kg.</p>
      )}
      {editing && pricePerKg !== null && pricePerKg !== ingredient.price_per_kg && (
        <p className="muted">New price applies to new entries. Old entries keep the price they were saved with.</p>
      )}

      {error && <p className="banner error">{error}</p>}

      <div className="form-actions">
        <button type="button" className="btn-primary" onClick={handleSubmit} disabled={!canSave}>
          {saving ? "Saving..." : editing ? "Save changes" : "Save ingredient"}
        </button>
        {onCancel && (
          <button type="button" className="btn-ghost" onClick={onCancel}>
            Cancel
          </button>
        )}
      </div>
    </div>
  );
}