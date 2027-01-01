"""Cross-database elementary flow mapper and reconciliation engine."""

from __future__ import annotations

import hashlib
import re
from typing import Any, Optional

from app.db.manager import LayeredWorkspaceManager


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


class FlowMapper:
    """Reconciles external LCI elementary flows to VU.LCA.N canonical flows and logs unmapped items."""

    def __init__(self, manager: LayeredWorkspaceManager, source_system: str):
        self.manager = manager
        self.source_system = source_system
        self.flows_map = manager.get_flows_map()
        self.saved_mappings = {
            (m["source_system"], _norm(m["source_flow_name"]), _norm(m["source_compartment"])): m
            for m in manager.list_flow_mappings()
        }
        self._by_name_comp: dict[tuple[str, str, bool], str] = {}
        self._by_synonym: dict[tuple[str, bool], str] = {}
        self._by_cas: dict[tuple[str, str, bool], str] = {}
        self._build_indices()
        self.auto_mapped_count = 0
        self.unmapped_count = 0

    def _build_indices(self) -> None:
        for fid, f in self.flows_map.items():
            if f["flow_type"] != "ELEMENTARY":
                continue
            comp = _norm(f.get("compartment", ""))
            is_lt = bool(f.get("is_long_term", False))
            self._by_name_comp[(_norm(f["name"]), comp, is_lt)] = fid
            self._by_synonym[(_norm(f["name"]), is_lt)] = fid
            for syn in f.get("synonyms", []):
                self._by_synonym[(_norm(syn), is_lt)] = fid
            cas = (f.get("cas_number") or "").strip()
            if cas:
                self._by_cas[(cas, comp, is_lt)] = fid

    def resolve_elementary(
        self,
        name: str,
        compartment: str = "",
        sub_compartment: str = "",
        unit: str = "kg",
        cas_number: str = "",
    ) -> tuple[str, float]:
        """Return (canonical_flow_id, conversion_factor) for an external elementary flow."""
        full_comp = f"{compartment}/{sub_compartment}".strip("/")
        is_lt = "long-term" in full_comp.lower() or "long term" in name.lower()
        comp_bucket = self._normalize_compartment(compartment or sub_compartment)

        # 1. Explicit saved mapping
        key = (self.source_system, _norm(name), _norm(full_comp))
        if key in self.saved_mappings and self.saved_mappings[key].get("target_flow_id"):
            m = self.saved_mappings[key]
            return m["target_flow_id"], float(m.get("conversion_factor", 1.0))

        # 2. Exact canonical name + compartment + LT
        n_name = _norm(name)
        hit = self._by_name_comp.get((n_name, comp_bucket, is_lt))
        if not hit and cas_number.strip():
            hit = self._by_cas.get((cas_number.strip(), comp_bucket, is_lt))
        if not hit:
            hit = self._by_synonym.get((n_name, is_lt))
        if not hit:
            # Fuzzy prefix match on canonical names (e.g. "Carbon dioxide, fossil" vs "Carbon dioxide, fossil, in air")
            for (syn, syn_lt), fid in self._by_synonym.items():
                if syn_lt == is_lt and syn and (n_name == syn or n_name.startswith(syn + " ") or syn.startswith(n_name + " ")):
                    hit = fid
                    break

        if hit:
            self.auto_mapped_count += 1
            return hit, 1.0

        # 3. Unmapped: create a dedicated canonical flow + log UNMAPPED entry in Flow-Mapping Workbench
        digest = hashlib.blake2b(f"{self.source_system}:{name}:{full_comp}".encode(), digest_size=6).hexdigest()
        new_flow_id = f"ef-ext-{digest}"
        self.manager.upsert_flows(
            [
                {
                    "id": new_flow_id,
                    "name": name,
                    "flow_type": "ELEMENTARY",
                    "unit": unit or "kg",
                    "compartment": comp_bucket.title() if comp_bucket else "Unspecified",
                    "sub_compartment": sub_compartment,
                    "is_long_term": is_lt,
                    "cas_number": cas_number,
                    "synonyms": [name],
                    "description": f"Imported from {self.source_system}",
                }
            ]
        )
        self.manager.upsert_flow_mapping(
            {
                "id": f"fm-{digest}",
                "source_system": self.source_system,
                "source_flow_name": name,
                "source_compartment": full_comp,
                "target_flow_id": new_flow_id,
                "conversion_factor": 1.0,
                "status": "UNMAPPED",
            }
        )
        self.unmapped_count += 1
        return new_flow_id, 1.0

    def ensure_product_flow(self, name: str, unit: str = "kg", flow_type: str = "PRODUCT", flow_id: Optional[str] = None) -> str:
        """Reuse or create a canonical PRODUCT/WASTE flow."""
        n_name = _norm(name)
        for fid, f in self.flows_map.items():
            if f["flow_type"] == flow_type and _norm(f["name"]) == n_name:
                return fid
        fid = flow_id or f"{'wf' if flow_type == 'WASTE' else 'pf'}-{hashlib.blake2b(n_name.encode(), digest_size=6).hexdigest()}"
        entry = {
            "id": fid,
            "name": name,
            "flow_type": flow_type,
            "unit": unit or "kg",
            "compartment": "Imported",
            "sub_compartment": self.source_system,
            "synonyms": [name],
        }
        self.manager.upsert_flows([entry])
        self.flows_map[fid] = entry
        return fid

    @staticmethod
    def _normalize_compartment(raw: str) -> str:
        r = (raw or "").lower()
        if "air" in r:
            return "air"
        if "water" in r or "ocean" in r or "river" in r or "ground" in r:
            return "water"
        if "soil" in r or "agricultural" in r:
            return "soil"
        if "resource" in r or "natural" in r or "land" in r:
            return "resource"
        return _norm(raw)
