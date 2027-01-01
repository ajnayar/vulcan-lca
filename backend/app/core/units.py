"""Canonical Unit Registry & automatic dimensional unit conversion."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class UnitDef:
    symbol: str
    dimension: str
    to_base: float
    base_symbol: str
    name: str


CANONICAL_UNITS: dict[str, UnitDef] = {
    # Mass (base: kg)
    "kg": UnitDef("kg", "mass", 1.0, "kg", "Kilogram"),
    "g": UnitDef("g", "mass", 1e-3, "kg", "Gram"),
    "mg": UnitDef("mg", "mass", 1e-6, "kg", "Milligram"),
    "ug": UnitDef("ug", "mass", 1e-9, "kg", "Microgram"),
    "µg": UnitDef("µg", "mass", 1e-9, "kg", "Microgram"),
    "t": UnitDef("t", "mass", 1000.0, "kg", "Metric tonne"),
    "tonne": UnitDef("tonne", "mass", 1000.0, "kg", "Metric tonne"),
    "lb": UnitDef("lb", "mass", 0.45359237, "kg", "Pound"),
    "oz": UnitDef("oz", "mass", 0.028349523125, "kg", "Ounce"),
    # Energy (base: MJ)
    "MJ": UnitDef("MJ", "energy", 1.0, "MJ", "Megajoule"),
    "kJ": UnitDef("kJ", "energy", 1e-3, "MJ", "Kilojoule"),
    "J": UnitDef("J", "energy", 1e-6, "MJ", "Joule"),
    "GJ": UnitDef("GJ", "energy", 1000.0, "MJ", "Gigajoule"),
    "kWh": UnitDef("kWh", "energy", 3.6, "MJ", "Kilowatt-hour"),
    "MWh": UnitDef("MWh", "energy", 3600.0, "MJ", "Megawatt-hour"),
    "Wh": UnitDef("Wh", "energy", 3.6e-3, "MJ", "Watt-hour"),
    "BTU": UnitDef("BTU", "energy", 0.001055056, "MJ", "British thermal unit"),
    # Volume (base: m3)
    "m3": UnitDef("m3", "volume", 1.0, "m3", "Cubic meter"),
    "m³": UnitDef("m³", "volume", 1.0, "m3", "Cubic meter"),
    "L": UnitDef("L", "volume", 1e-3, "m3", "Liter"),
    "l": UnitDef("l", "volume", 1e-3, "m3", "Liter"),
    "mL": UnitDef("mL", "volume", 1e-6, "m3", "Milliliter"),
    "gal": UnitDef("gal", "volume", 0.003785411784, "m3", "US gallon"),
    # Area (base: m2)
    "m2": UnitDef("m2", "area", 1.0, "m2", "Square meter"),
    "m²": UnitDef("m²", "area", 1.0, "m2", "Square meter"),
    "ha": UnitDef("ha", "area", 10000.0, "m2", "Hectare"),
    "km2": UnitDef("km2", "area", 1e6, "m2", "Square kilometer"),
    # Land occupation (base: m2*yr)
    "m2*yr": UnitDef("m2*yr", "land_occupation", 1.0, "m2*yr", "Square meter-year"),
    "m2a": UnitDef("m2a", "land_occupation", 1.0, "m2*yr", "Square meter-year"),
    # Length (base: km)
    "km": UnitDef("km", "length", 1.0, "km", "Kilometer"),
    "m": UnitDef("m", "length", 1e-3, "km", "Meter"),
    "mi": UnitDef("mi", "length", 1.609344, "km", "Mile"),
    # Freight transport (base: t*km)
    "t*km": UnitDef("t*km", "transport", 1.0, "t*km", "Tonne-kilometer"),
    "tkm": UnitDef("tkm", "transport", 1.0, "t*km", "Tonne-kilometer"),
    "kg*km": UnitDef("kg*km", "transport", 1e-3, "t*km", "Kilogram-kilometer"),
    # Count / Items (base: item)
    "item": UnitDef("item", "count", 1.0, "item", "Item / Piece"),
    "p": UnitDef("p", "count", 1.0, "item", "Piece"),
    "unit": UnitDef("unit", "count", 1.0, "item", "Unit"),
    "pcs": UnitDef("pcs", "count", 1.0, "item", "Pieces"),
    # Radioactivity (base: kBq)
    "kBq": UnitDef("kBq", "radioactivity", 1.0, "kBq", "Kilobecquerel"),
    "Bq": UnitDef("Bq", "radioactivity", 1e-3, "kBq", "Becquerel"),
    # Currency (base: USD)
    "USD": UnitDef("USD", "currency", 1.0, "USD", "US Dollar"),
    "EUR": UnitDef("EUR", "currency", 1.08, "USD", "Euro"),
}


def conversion_factor(from_unit: str, to_unit: str) -> float:
    """Return multiplier `k` such that `value * k` converts from_unit to to_unit."""
    if from_unit == to_unit or not from_unit or not to_unit:
        return 1.0
    u_from = CANONICAL_UNITS.get(from_unit)
    u_to = CANONICAL_UNITS.get(to_unit)
    if u_from is None or u_to is None:
        return 1.0
    if u_from.dimension != u_to.dimension:
        raise ValueError(
            f"Incompatible unit dimensions: '{from_unit}' ({u_from.dimension}) "
            f"vs '{to_unit}' ({u_to.dimension})"
        )
    return u_from.to_base / u_to.to_base


def convert_amount(amount: float, from_unit: str, to_unit: str) -> float:
    """Convert numeric amount between compatible units."""
    return amount * conversion_factor(from_unit, to_unit)


def list_units() -> list[dict[str, object]]:
    """Return serializable catalog of canonical units."""
    seen: set[str] = set()
    out: list[dict[str, object]] = []
    for sym, u in CANONICAL_UNITS.items():
        if sym in seen:
            continue
        seen.add(sym)
        out.append(
            {
                "symbol": u.symbol,
                "name": u.name,
                "dimension": u.dimension,
                "base_symbol": u.base_symbol,
                "to_base": u.to_base,
            }
        )
    return out
