# Phase 10G — CareAI Pharmacy Discovery: Clickable Nearby Pharmacy Results Below Map

**Date:** 2026-12-03
**Project Root:** `C:\Users\nehal\OneDrive\Documents\Colorectal_Cancer_Project`

---

## 1. Objective & Summary of Changes
Extended CareAI's existing OpenStreetMap (Nominatim + Overpass) Pharmacy Discovery feature so that after searching by PIN code or area, users see both the embedded OpenStreetMap map (`#careai-pharmacy-map-frame`) and a separate **Nearby Pharmacies** section (`#careai-nearby-pharmacies-section`) directly below it, with individual **View Pharmacy**, **Get Directions**, and **Show on map** controls for each returned pharmacy.

### Files Modified / Created
- `services/careai_pharmacy_service.py`:
  - Added thread-safe, in-memory TTL caching (`_GEOCODE_CACHE`, `_OVERPASS_CACHE`, 10-minute TTL, max 128 entries, never persisted) and a minimum 1.0-second Nominatim rate-limit interval (`_NOMINATIM_MIN_INTERVAL_SEC`), plus `clear_pharmacy_caches()` for tests.
  - Extended `fetch_nearby_osm_pharmacies()` to capture `osm_type` (`node`/`way`/`relation`) and `osm_id`, build individual `view_url` links (`https://www.openstreetmap.org/<type>/<id>` or `?mlat=<lat>&mlon=<lon>#map=17/<lat>/<lon>` fallback), build origin-to-destination `directions_url` links using the searched PIN-code coordinates as origin (`include_origin=True` for both manual and geolocation modes), and handle missing address, phone, or coordinate fields gracefully without fabricating data.
  - Included `"osm_attribution": "© OpenStreetMap contributors"` in `discover_pharmacies()` responses.
- `services/careai_service.py`:
  - Updated `validate_pharmacy_discovery_payload()` so numeric PIN-code inputs require a valid 6-digit PIN (`^[1-9][0-9]{5}$`, normalizing spaces/hyphens) and return `careai.err_pharmacy_invalid_pin` when invalid.
- `static/js/care_ai.js`:
  - Added `pharmacyInFlight` button locking (`#careai-pharmacy-search-btn`, `#careai-location-btn`) and `pharmacyRequestSeq` stale-response protection so earlier PIN searches never overwrite newer results.
  - Added a loading spinner box (`careai-pharmacy-loading-box`) during lookup.
  - Rendered `<section id="careai-nearby-pharmacies-section">` directly below `#careai-pharmacy-map-frame` with the **Nearby Pharmacies** heading, scrollable `.careai-pharmacy-list`, pharmacy cards (name with pin icon, address or unavailable label, phone or unavailable label, Haversine distance when coordinates exist, **Show on map**, **View Pharmacy**, and **Get Directions** with `target="_blank" rel="noopener noreferrer"`), OSM attribution, and honest empty-state fallback.
- `static/css/style.css`:
  - Styled `.careai-nearby-section`, `.careai-nearby-heading`, `.careai-pharmacy-loading-box`, scrollable `.careai-pharmacy-list`, and mobile (`<= 640px`) vertical stacking for `.careai-pharmacy-card-actions`.
- `static/i18n/en.json`, `ta.json`, `te.json`, `hi.json`:
  - Added/updated `careai.pharmacy_nearby_heading`, `careai.pharmacy_view_btn`, `careai.pharmacy_directions_btn`, `careai.pharmacy_open_osm`, `careai.pharmacy_no_live_results`, and `careai.err_pharmacy_invalid_pin` across all 4 locales (`613` keys each).
- `tests/test_phase10g_pharmacy_results_list.py` (created) and `tests/test_phase10d_careai.py` / `tests/test_phase10f_careai_refinement.py` (updated key parity count to `613`).

---

## 2. Live OpenStreetMap vs. Mocked Verification (Honest Separation)
- **Tested with Mocked OpenStreetMap Data (`tests/test_phase10g_pharmacy_results_list.py`):**
  - Valid (`600001`, `600 001`) and invalid (`12`, `12345`, `000000`, `9999999`, `!!@@`) PIN/area validation.
  - Multiple Overpass pharmacy results sorted by Haversine distance, individual `View Pharmacy` OSM object URLs (`/node/1001`, `/way/2002`) and coordinate fallback (`?mlat=13.095&mlon=80.285#map=17/13.095/80.285`), and individual `Get Directions` URLs (`route=13.0827%2C80.2707%3B13.086%2C80.278`).
  - Missing address/phone and missing coordinates (handled without fabrication or crashes; `distance_km: None`, `directions_url: None`, `view_url` via OSM node ID).
  - Empty Overpass results, Overpass timeout (`TimeoutError`), Nominatim failure (`OSError`), and PIN change refresh (`600001` -> `560001`).
- **Tested Live in Chrome (`http://127.0.0.1:5000/care-ai`):**
  - **Live Nominatim + Map + Empty Overpass Fallback (`600001`):** Nominatim geocoded `600001` (`13.08364, 80.27176`) and rendered `#careai-pharmacy-map-frame`. Live Overpass returned **0 listings** in this environment; CareAI honestly displayed `#careai-nearby-pharmacies-section` ("Nearby Pharmacies") directly below the map with `"No individual pharmacy listings could be retrieved for the searched area."` and `"Open Nearby Pharmacies in OpenStreetMap (600001)"` (`href="https://www.openstreetmap.org/search?query=pharmacy+600001"`).
  - **Invalid PIN (`"123"`):** Displayed `"Please enter a valid 6-digit PIN code (for example, 600001) or an area/city name."`
  - **Responsive Layout:** Desktop (`1397px` viewport, `scrollWidth === 1397`) and Mobile (`390×844`, `scrollWidth === 390`) showed zero horizontal overflow and zero uncaught JS runtime errors.

---

## 3. Automated Regression & Parity Results (After Final Edit)
- **Full 20-module `.venv` suite:** `127/127` tests passed (`Ran 127 tests in 47.363s — OK`), including `tests/test_phase10g_pharmacy_results_list.py` (`5/5` passed) and `tests/test_phase10g_final_integration.py` (`4/4` passed).
- **Isolated BRFSS TensorFlow suite (`.venv_tf`):** `13/13` tests passed (`Ran 13 tests in 4.606s — OK`).
- **Frontend syntax & i18n parity:** `node --check static/js/care_ai.js` exited `0`; 4-locale JSON key parity passed (`613` keys across `en`, `ta`, `te`, `hi`).

---

## 4. Preserved Functionality
Confirmed no changes to CareAI medical NLU/guidance, NHIS/BRFSS models and thresholds, user authentication, opt-in saved history, PWA caching/security, voice input/output, online pharmacy portal links, or clinical safety boundaries (no fabricated pharmacy details, stock claims, or prescriptions).
