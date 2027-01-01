<p align="center">
  <img src="frontend/assets/vulcan-logo.svg" alt="VU·LCA·N — Very Useful Life Cycle Analysis Tool by Nayar" width="760" />
</p>

# VU·LCA·N — Open Source Life Cycle Assessment Platform

**VU·LCA·N** (**V**ery **U**seful **L**ife **C**ycle **A**nalysis **T**ool by **N**ayar) is a local-first, open-source (Apache 2.0) Life Cycle Assessment workbench designed for ISO 14040/14044 & EN 15804 practitioners, researchers, and engineers.

## Key Capabilities

- **Clean-Room Sparse Matrix LCA Engine**:
  - Compiles explicit `INPUT`/`OUTPUT` + `PRODUCT`/`WASTE`/`ELEMENTARY` + `is_avoided` exchanges into signed square technosphere ($A$) and regionalized biosphere ($B$) matrices ($s = A^{-1}f$, $g = Bs$, $h = Cg$).
  - Cached sparse LU factorization (`scipy.sparse.linalg.splu` SuperLU when SciPy is installed, with an automatic built-in pure-Python sparse LU fallback `vulcan-pure-lu` for zero-dependency offline execution).
  - Multi-output allocation (`ECONOMIC`, `PHYSICAL_MASS`, `PHYSICAL_ENERGY`, `CAUSAL`, `SUBSTITUTION`), hierarchical AST-evaluated parameters (`GLOBAL → PROJECT → PROCESS`), automatic unit conversions, and location-fallback provider linking (`ISO → Region → RoW → GLO`).
- **Layered SQLite Persistence**:
  - `registry.db` holds canonical elementary/product flows, 27+ LCIA methods, global parameters, and cross-database flow mappings.
  - `libraries/*.sqlite` stores immutable Reference LCI Libraries (e.g., starter pack, ecoinvent imports).
  - `projects/*.sqlite` stores lightweight editable foreground project models referencing background libraries.
- **32 Built-in LCIA Methods + Custom Method Authoring + LT/no-LT, Biogenic & Flow-Coverage Diagnostics**:
  - **Multi-Issue**: EF 3.1, EF 3.0, ReCiPe 2016 Midpoint (H / I / E), ReCiPe 2016 Endpoint (H/A, I/A, E/A), TRACI 2.2 (Regionalized), TRACI 2.1, IMPACT World+ v2.1, CML-IA v4.8, ILCD 2011 Midpoint+, IMPACT 2002+ (14-category Midpoint & 4-area Endpoint).
  - **Single-Issue & Specialized**: IPCC 2021 AR6 (GWP 20/100/500 & GTP 20/100/500), AWARE v1.2 (regionalized water scarcity), USEtox 2, Cumulative Energy Demand (CED), Cumulative Exergy Demand (CExD), MarILCA (marine plastics), Crustal Scarcity Indicator (CSI).
  - **Regional, Sector-Specific & Monetary**: EN 15804+A2 / ISO 21930 (EPD), Ecological Scarcity 2021 (Swiss UBP), BEES+ (NIST), Environmental Prices (CE Delft EUR), EPS 2020d (ELU).
  - **Uncharacterized Elementary Flow Diagnostic**: Automatically reports exact characterization coverage % and flags any inventory emissions lacking CFs or excluded by `no-LT` / `Biogenic C OFF` toggles.
- **Analytics & Visualizations**:
  - Interactive GaBi-style **Process Plan Flowsheet Canvas** (pan/zoom, drag-to-arrange, port-to-port wiring) synchronized with a SimaPro-style **Tabular Exchange/Formula/DQI Editor**.
  - **Interactive Sankey / Process Network** with live Cut-Off % slider, **EN 15804 A1–D Stage Breakdown**, **Pareto Hotspots & Treemap**, **Normalization/Radar/Single-Score Charts**, **Structural Path Analysis (SPA)**, **Geographic Choropleth World Map**, **Comparative LCA & Waterfall Stage Deltas**, **Parameter Sensitivity Tornado & Sweep Curves**, **Correlated Paired Monte Carlo (SSE async jobs)**, and **ISO 14044 Pedigree DQI**.
- **Bundled Open Reference LCI Library (33 unit processes) & 3 Benchmark Projects**:
  - **Beverage Packaging & EV Battery Showcase**: Virgin Aluminium Can vs. Recycled Aluminium Can (72% PCR) vs. PET Bottle (full EN 15804 A1–D + marine plastic leakage) & 1 kWh NMC811 EV Battery Pack.
  - **Construction & EPD Benchmark (EN 15804+A2 / BEES+)**: Reinforced OPC Concrete vs. Low-Carbon SCM Concrete (CEM III/B + EAF Rebar) vs. Cross-Laminated Mass Timber (CLT with biogenic CO₂ sequestration & CHP Module D credits).
  - **Power Generation & Decarbonization Benchmark (1 MWh)**: Utility Solar PV (`US-CA`), Onshore Wind (`US-PA`), Natural Gas CCGT (`US`), US Grid Mix, and Norway Hydro.
- **Bidirectional Interoperability & Publication Exports**:
  - Importers for **EcoSpold2 (ecoinvent v3.x)**, **openLCA JSON-LD** (processes + LCIA method packs), **SimaPro CSV**, and **ILCD / EN 15804 EPD XML** with a **Flow-Mapping Workbench**.
  - Bidirectional LCI exports to **openLCA JSON-LD** and **SimaPro CSV**, plus high-DPI **SVG & 2× PNG** charts, multi-sheet **Excel (`.xlsx`)**, **CSV**, and printable **ISO 14040/14044 & EN 15804 HTML/PDF** reports.

## Quickstart

```bash
python3 run.py
```

Then open `http://localhost:8000` in your browser.

To install optional SciPy/OpenPyXL accelerators on a networked machine:

```bash
pip install -e "backend[scientific]"
```

## License

Licensed under the [Apache License, Version 2.0](LICENSE).
