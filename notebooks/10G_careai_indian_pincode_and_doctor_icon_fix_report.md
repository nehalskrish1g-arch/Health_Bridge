# Phase 10G — Indian PIN-Code Location Resolution & CareAI Doctor Question Icon Correction Report

**Date:** 2026-12-03
**Project Root:** `C:\Users\nehal\OneDrive\Documents\Colorectal_Cancer_Project`

---

## 1. Root Cause
1. **Unrestricted Global OpenStreetMap Search Fallback:** Although `geocode_area_nominatim()` resolved `"600001"` to Chennai, `discover_pharmacies()` in `services/careai_pharmacy_service.py` previously set `external_map_url = "https://www.openstreetmap.org/search?query=pharmacy+600001"` and `geocode_area_nominatim()` queried Nominatim without `countrycodes=in`, `postalcode`, or country validation. Clicking the fallback link on OpenStreetMap opened a global search returning unrelated international results (US, Canada, Mexico).
2. **Doctor Prompt Card Translation Icon:** `templates/care_ai.html` rendered `#careai-doctor-translate-trigger` (languages icon) alongside the `"What should I discuss with my doctor?"` welcome card (`careai.prompt_2`), which the user requested removed while keeping the checklist and its message-level translation, copy, and read-aloud controls.

---

## 2. Exact Files Changed
- `services/careai_pharmacy_service.py`:
  - Updated `geocode_area_nominatim()` to recognise 6-digit Indian PIN codes (`^[1-9][0-9]{5}$`), query Nominatim with `postalcode=<pin>&country=India&countrycodes=in&addressdetails=1` (with `q=<pin>, India&countrycodes=in` fallback), and apply `countrycodes=in` to area searches.
  - Added `_is_valid_indian_nominatim_result()` and `_parse_indian_coords()` to validate Indian location metadata and reject foreign results.
  - Updated `discover_pharmacies()` so resolved coordinates set `external_map_url` to `https://www.openstreetmap.org/?mlat={center_lat}&mlon={center_lon}#map=15/{center_lat}/{center_lon}` (and if Nominatim fails, `https://www.openstreetmap.org/search?query={q},+India`), never opening an unrestricted global `pharmacy <pin>` search.
  - Preserved existing Overpass search around resolved coordinates, Haversine distance, deduplication, TTL cache, and 1.0s Nominatim rate limiting.
- `templates/care_ai.html`:
  - Removed `#careai-doctor-translate-trigger` from the `"What should I discuss with my doctor?"` prompt card while preserving `data-doctor-checklist="true"`, the prompt text, and its Read Aloud button.
- `tests/test_phase10g_pharmacy_results_list.py` & `tests/test_phase10f_careai_refinement.py`:
  - Extended regression tests for `600001`, `603103`, foreign-result rejection, `countrycodes=in` & `postalcode` parameters, coordinate-centered empty-state URLs, caching, area searches, and removal of `#careai-doctor-translate-trigger` with checklist translation/copy/read-aloud preserved.

---

## 3. Automated Test Results (After Final Edit)
- **Full 20-module `.venv` suite:** `130/130` tests passed (`Ran 130 tests in 64.636s — OK`).
- **Isolated BRFSS TensorFlow suite (`.venv_tf`):** `13/13` tests passed (`Ran 13 tests in 4.642s — OK`).
- **JavaScript syntax check:** `node --check static/js/care_ai.js` exited `0`.
- **4-locale JSON parity:** Passed (`613` keys across `en`, `ta`, `te`, `hi`, `PARITY_OK`).

---

## 4. Live External-Service & Browser Verification (`http://127.0.0.1:5000/care-ai`)
### Desktop (`1280×800`, hard-reloaded)
- **Doctor Question Card:** Confirmed `#careai-doctor-translate-trigger` is absent from the DOM (`false`); clicking `"What should I discuss with my doctor?"` returned the doctor discussion checklist with **Read message aloud**, **Translate Checklist**, and **Copy checklist** controls intact.
- **PIN `600001` (Live Nominatim + Overpass):**
  - Map centered on Chennai (`13.08418, 80.27247`).
  - `#careai-nearby-pharmacies-section` rendered below `#careai-pharmacy-map-frame`.
  - Live Overpass returned **0 listings** in this environment; fallback link `href` was `https://www.openstreetmap.org/?mlat=13.08418&mlon=80.27247#map=15/13.08418/80.27247` (no `search?query=pharmacy+600001`).
- **PIN `603103` (Live Nominatim + Overpass):**
  - Map updated to Kelambakkam/Padur/Chengalpattu (`12.81892, 80.22016`).
  - `#careai-nearby-pharmacies-section` refreshed with no stale `600001` data; live Overpass returned **0 listings**; fallback link `href` was `https://www.openstreetmap.org/?mlat=12.81892&mlon=80.22016#map=15/12.81892/80.22016` (no `search?query=pharmacy+603103`).
- **Layout & Console:** `scrollWidth <= innerWidth` (`1397 <= 1397`), `0` JS console errors.

### Mobile (`390×844`)
- Verified welcome screen layout without horizontal overflow and `0` JS console errors.
- **Note:** On mobile emulation, clicking the mobile sidebar Pharmacy Discovery button timed out waiting for interactability (`evaluate_script` also timed out), so `603103` inside the `390×844` mobile Pharmacy Discovery view was not re-tested in this pass (mobile Pharmacy Discovery layout for `600001` was verified in the preceding pass at `390×844`).

---

## 5. Remaining Limitations
- Live Overpass returned `0` `amenity=pharmacy` listings for `600001` and `603103` in this environment, so live per-card `View Pharmacy` / `Get Directions` rendering with real Overpass records could not be observed live (verified via mocked tests in `tests/test_phase10g_pharmacy_results_list.py`).
- Mobile `390×844` re-check of `603103` Pharmacy Discovery was incomplete due to DevTools mobile sidebar click timeout.
