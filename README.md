# Universal Modular Rear-Tray Rack, Utility Backplane & Cartridge Ecosystem

Public specification portal and interactive QualiaDB / VibeScript showcase for the **OEM-Agnostic Universal Modular Rear-Tray Rack, 48 V DC ELV Utility Backplane & Cartridge Ecosystem** (reference chassis profile `REF-PLT-01`: Isuzu NQS 80-175 4×4 Crew, 8.0 t GVM).

- **Live Site (GitHub Pages):** https://mediaprophet.github.io/transport-cassettes/
- **Repository:** https://github.com/mediaprophet/transport-cassettes

## What Is Included

| Layer / Artefact | Path | Description |
| --- | --- | --- |
| Manifest (`yaml-ld-q42` v2) | [`manifest.q42.yaml`](manifest.q42.yaml) | Maps ecosystem layers `L0`–`L6QuantumPhysics` and sealed assets |
| QualiaDB Vault (`.q42` v4) | [`data/transport-cassettes.q42`](data/transport-cassettes.q42) | Sealed 27,415-byte vault (364 packed 48-byte NQuins, 447 lexicon terms) |
| N3 Ontology | [`ontology/transport-cassettes.n3`](ontology/transport-cassettes.n3) | Canonical `rck:`, `crg:`, `sdg:`, and `econ:` triples |
| Gate 4 SHACL Shapes | [`ontology/cartridge-shapes.ttl`](ontology/cartridge-shapes.ttl) | Cartridge mass, height, adhesive-free seal, DRM-free & offline manual rules |
| Synth 3D CAD (`.10d` v2) | [`assets/cad/`](assets/cad/) | `modular-rack-3x2.10d` (1,022 tris), `plinth-std-1x1.10d` (318 tris), `transport-cassettes.hmc` |
| Illustrated Deck (PDF + Slides) | [`Universal_Modular_Truck_Architecture.pdf`](Universal_Modular_Truck_Architecture.pdf) · [`assets/slides/`](assets/slides/) | 15-slide illustrated architecture deck (17.15 MiB) + extracted 1344×756 JPEGs for `media.html` |
| Exploratory Video Playlist | [transport-foundations (YouTube)](https://www.youtube.com/playlist?list=PLWPOOKFwjw8I) | 4 unlisted draft videos (caveat: early conceptual outputs; written ICD/models remain authoritative) |
| CAD Recipe | [`recipes/modular_rack_3x2.vibe`](recipes/modular_rack_3x2.vibe) | Parametric VibeScript manifold recipe verified by `synth_verify_outputs` |
| WASM Runtime | [`site/pkg/`](site/pkg/) | Client-side `qualia_webcivics_bg.wasm` and `vibe_wasm_bg.wasm` |
| Static Site Builder | [`tooling/build_site.py`](tooling/build_site.py) | Zero-dependency Python 3 stdlib extractor for all 6 `.docx` and 3 `.xlsx` files |
| Source Specifications | Repository root (`*.docx`, `*.xlsx`) | All 10 original files preserved untouched |

> **Archive & Preview Notes:**
> - One earlier 221 KB draft (`Commercial Business Proposition, AU R&D Strategy, NPV & Pre-Purchase Viability Gate.docx`) contains 0 paragraphs (embedded fonts only); it is preserved untouched in the repo root and noted on the Documents page.
> - Both `.10d` v2 containers passed `synth_verify_outputs` (`crc32c_valid: true`, `strict_replay_verified: true`). Preview PNGs are z-buffered isometric projections generated from the exact parametric geometry in `recipes/modular_rack_3x2.vibe` because the installed Synth native Vulkan offscreen previewer currently reports `EXPERIMENTAL_RAY_QUERY` on RTX 5070 hardware.
> - The UN SDG Excel workbook models `.q42` ESG SaaS subscriptions at `$288 AUD/pod/yr` (68% attach), whereas the companion SDG Word narrative mentions `$180 AUD/pod/yr`; both source files are preserved unmodified.

## Build & Preview Locally

No third-party Python packages are required (stdlib only):

```bash
python tooling/build_site.py
python -m http.server 8742 --directory _site
```

Then open `http://127.0.0.1:8742/`.

## GitHub Pages Publishing

The built `_site/` bundle is published on the `gh-pages` branch and served at `https://mediaprophet.github.io/transport-cassettes/`.

If you want GitHub Actions to rebuild and deploy automatically on every push to `main` (requires the `workflow` OAuth scope on your GitHub CLI token):

1. Run `gh auth refresh -h github.com -s workflow`
2. Move `tooling/github-pages.workflow.yml` to `.github/workflows/pages.yml`
3. Commit and push to `main`, then switch **Settings → Pages → Build and deployment → Source** to **GitHub Actions**.

## Licensing (Dual Basis: CC BY-NC-ND 4.0 OR Commercial NPV Licence)

**Copyright (c) 2026 Timothy Charles Holborn**  
https://www.linkedin.com/in/ubiquitous/ | timothy.holborn@gmail.com

This work is licensed under **either**:

1. **Attribution-NonCommercial-NoDerivatives 4.0 International (`CC BY-NC-ND 4.0`)** — see [`LICENSE`](LICENSE), matching [`mediaprophet/qualiaDB/blob/main/LICENSE`](https://github.com/mediaprophet/qualiaDB/blob/main/LICENSE); **or**
2. **Commercial Rights / OEM Licensing / Buyout (NPV Valuation Basis)** — separate written agreement priced against the reconciled 2027–2036 post-tax NPV and Day-0 Stage-Gate `rNPV` model (`$25.55M AUD` Day-0 `rNPV` · `$108.98M AUD` Executed Base 10-Yr NPV · `$381.69M AUD` Base Enterprise NPV incl. `g = 2.5%` terminal value). Applies **solely to the Transport Cassettes mechanical, electrical, and cartridge interface specifications** — see [`LICENSE-COMMERCIAL.md`](LICENSE-COMMERCIAL.md) and [`tooling/npv_valuation.py`](tooling/npv_valuation.py).

> **Explicit Exclusion of Background & Platform IP:** **QualiaDB**, **Webizen**, **VibeScript**, **Etalon**, **Webizen AI Synth**, **Aether**, **Poet**, **Hypermedia-Production**, **QAP Compiler**, the **`.q42`/`NQuin48`/`.10d`/`.hmc`/`.qap`/`.qar`** container/runtime architectures, and the bundled demonstration WASM/JS runtimes (`site/pkg/webcivics/`, `site/pkg/vibe/`, `site/js/vendor/`) are **explicitly excluded** from any Transport Cassettes commercial licence, option, or NPV-based buyout. They remain separately owned by Timothy Charles Holborn under their own `CC BY-NC-ND 4.0` licences and require separate commercial agreements. Any `.q42` telemetry/ESG subscription line in the financial model represents downstream per-pod runtime service fees, not a sale or transfer of QualiaDB, Webizen, or VibeScript.

Full interactive valuation explorer: `economics.html#npv-valuation`.
