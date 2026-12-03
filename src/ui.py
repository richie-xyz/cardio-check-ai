"""Teal reference UI styling, verbatim CSS, inline SVGs, and static HTML components."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

GOOGLE_FONTS_IMPORT = (
    "@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700;800&display=swap');"
)

# Verbatim CSS from design/teal_reference.html <style> block
REFERENCE_CSS = """body{margin:0}
.pg{font-family:Nunito,system-ui,sans-serif;background:#DDF0EE;color:#0B3F46;min-height:100%;box-sizing:border-box;padding:28px 32px;position:relative;overflow:hidden}
.pg *{box-sizing:border-box}
.frame{position:relative;max-width:1296px;margin:0 auto;display:flex;background:#EEF8F7;border-radius:32px;overflow:hidden;box-shadow:0 20px 50px rgba(16,95,104,.15)}
.side{width:104px;flex:none;background:#2E7F84;padding:24px 0;display:flex;flex-direction:column;align-items:center;gap:10px}
.side a{display:flex;flex-direction:column;align-items:center;gap:4px;width:84px;padding:12px 0;border-radius:18px;color:#fff;font-size:12px;font-weight:700;text-decoration:none;text-align:center}
.side a.on{background:#fff;color:#105F68;box-shadow:0 6px 16px rgba(0,0,0,.15)}
.main{flex:1;min-width:0;padding:28px 32px 40px}
.card{background:#fff;border-radius:24px;padding:20px 26px;box-shadow:0 10px 30px rgba(16,95,104,.10)}
.card h2{display:flex;align-items:center;margin:0 0 4px;font-size:18px;font-weight:800;color:#105F68}
.chip{display:inline-flex;align-items:center;justify-content:center;width:38px;height:38px;border-radius:14px;margin-right:12px}
.row{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:10px 0;border-top:1px solid #E3F0EE;font-size:14px}
.row:first-of-type{border-top:0}
.q{max-width:55%;line-height:1.4}
.q small{color:#4B6B6F;font-size:12px}
.seg{display:inline-flex;border:2px solid #9ED5D1;border-radius:999px;overflow:hidden;flex:none}
.seg button{font:inherit;font-size:13px;font-weight:700;min-height:38px;padding:0 18px;border:0;background:#fff;color:#105F68;cursor:pointer}
.seg button.on{background:#2E7F84;color:#fff}
select,.num{font:inherit;font-size:14px;min-height:40px;border:2px solid #9ED5D1;border-radius:14px;background:#fff;color:#0B3F46;padding:0 12px;min-width:200px}
.num{min-width:0;width:90px}
.sl{display:flex;align-items:center;gap:12px}
.sl input{width:180px;accent-color:#2E7F84}
.sl b{width:24px;text-align:right}
.grid{display:grid;grid-template-columns:minmax(0,1fr) 380px;gap:24px;align-items:start;margin-top:18px}
.stack{display:flex;flex-direction:column;gap:18px}
.rside{position:sticky;top:16px}
.btn{font:inherit;font-size:13px;font-weight:700;min-height:40px;padding:0 18px;border:2px solid #9ED5D1;border-radius:999px;background:#fff;color:#105F68;cursor:pointer}
.btn.go{background:#F4A261;border-color:#F4A261;color:#4A2500}
.pill{display:inline-flex;align-items:center;gap:8px;background:#FEF2F2;color:#B91C1C;border:1px solid #FECACA;border-radius:999px;padding:6px 14px;font-weight:800;font-size:15px}
.fac{display:flex;justify-content:space-between;gap:12px;padding:9px 0;border-top:1px solid #E3F0EE;font-size:14px}
.up{color:#B91C1C;font-weight:700;white-space:nowrap}
.dn{color:#0F766E;font-weight:700;white-space:nowrap}
.muted{color:#4B6B6F;font-size:13px;line-height:1.5}
@media (max-width:1000px){.grid{grid-template-columns:1fr}.rside{position:static;order:-1}.q{max-width:100%}.row{flex-wrap:wrap}.side{display:none}}"""

# Streamlit adapter CSS mapping Streamlit containers/widgets to the exact reference classes and styles
STREAMLIT_ADAPTER_CSS = """
/* Hide default Streamlit chrome */
#MainMenu,
header[data-testid="stHeader"],
footer,
[data-testid="stToolbar"],
[data-testid="stDecoration"],
[data-testid="stStatusWidget"],
[data-testid="stSidebarCollapsedControl"] {
    display: none !important;
    visibility: hidden !important;
    height: 0 !important;
}

/* Outer page (.pg equivalent) */
html, body, .stApp,
[data-testid="stAppViewContainer"],
[data-testid="stAppViewContainer"] > .main,
section[data-testid="stMain"] {
    background-color: #DDF0EE !important;
    font-family: Nunito, system-ui, sans-serif !important;
    color: #0B3F46 !important;
}

[data-testid="stMainBlockContainer"],
.block-container {
    max-width: 1360px !important;
    padding: 28px 32px 36px !important;
    margin: 0 auto !important;
    position: relative !important;
}

[data-testid="stVerticalBlock"],
[data-testid="stElementContainer"],
[data-testid="stMarkdownContainer"] {
    font-family: Nunito, system-ui, sans-serif !important;
}

[data-testid="stVerticalBlockBorderWrapper"] > div {
    width: 100%;
}

/* Decorative botanical leaves at bottom-right behind .frame */
.cc-leaves {
    position: fixed;
    right: -20px;
    bottom: -10px;
    opacity: .9;
    z-index: 0;
    pointer-events: none;
}

/* Rounded outer frame (.frame equivalent) */
.st-key-cc_frame {
    position: relative !important;
    z-index: 1 !important;
    max-width: 1296px !important;
    margin: 0 auto !important;
    background: #EEF8F7 !important;
    border-radius: 32px !important;
    overflow: clip !important;
    box-shadow: 0 20px 50px rgba(16,95,104,.15) !important;
}

.st-key-cc_frame[data-testid="stVerticalBlock"],
.st-key-cc_frame[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
.st-key-cc_frame[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"] {
    display: flex !important;
    flex-direction: row !important;
    align-items: stretch !important;
    gap: 0 !important;
}

/* Left sidebar (.side equivalent) — stretches full height of frame */
.st-key-cc_side {
    width: 104px !important;
    min-width: 104px !important;
    max-width: 104px !important;
    flex: 0 0 104px !important;
    align-self: stretch !important;
    height: auto !important;
    background: #2E7F84 !important;
    padding: 24px 0 !important;
}

.st-key-cc_side[data-testid="stVerticalBlock"],
.st-key-cc_side[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
.st-key-cc_side[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"] {
    display: flex !important;
    flex-direction: column !important;
    align-items: center !important;
    gap: 10px !important;
}

.st-key-cc_side [data-testid="stElementContainer"] {
    width: auto !important;
    display: flex !important;
    justify-content: center !important;
}

/* Sidebar nav buttons (.side a equivalent) */
.st-key-cc_side .stButton > button {
    display: flex !important;
    flex-direction: column !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 4px !important;
    width: 84px !important;
    min-width: 84px !important;
    padding: 12px 0 !important;
    border-radius: 18px !important;
    border: 0 !important;
    background: transparent !important;
    color: #fff !important;
    font-family: Nunito, system-ui, sans-serif !important;
    font-size: 12px !important;
    font-weight: 700 !important;
    line-height: 1.2 !important;
    box-shadow: none !important;
    min-height: 0 !important;
    transition: background-color 0.15s ease, color 0.15s ease;
}

.st-key-cc_side .stButton > button:hover,
.st-key-cc_side .stButton > button:focus {
    background: rgba(255, 255, 255, 0.14) !important;
    color: #fff !important;
    box-shadow: none !important;
    outline: none !important;
}

.st-key-cc_side .stButton > button p {
    margin: 0 !important;
    font-size: 12px !important;
    font-weight: 700 !important;
    color: inherit !important;
    line-height: 1.2 !important;
}

.st-key-cc_side .stButton > button::before {
    content: "";
    display: block;
    width: 22px;
    height: 22px;
    background-color: currentColor;
    -webkit-mask-repeat: no-repeat;
    mask-repeat: no-repeat;
    -webkit-mask-position: center;
    mask-position: center;
    -webkit-mask-size: 22px 22px;
    mask-size: 22px 22px;
}

/* Exact SVG masks matching design/teal_reference.html sidebar icons */
.st-key-nav_predictor button::before {
    -webkit-mask-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='22' height='22' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M12 21s-7.500-4.600-9.600-9.200C.9 8.400 2.800 4.500 6.400 4.500c2.100 0 3.600 1.200 5.600 3.400 2-2.200 3.500-3.400 5.600-3.400 3.600 0 5.500 3.900 4 7.300C19.500 16.400 12 21 12 21z'/></svg>");
    mask-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='22' height='22' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M12 21s-7.500-4.600-9.600-9.200C.9 8.400 2.800 4.500 6.400 4.500c2.100 0 3.600 1.200 5.600 3.400 2-2.200 3.500-3.400 5.600-3.400 3.600 0 5.500 3.900 4 7.300C19.500 16.400 12 21 12 21z'/></svg>");
}

.st-key-nav_insights button::before {
    -webkit-mask-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='22' height='22' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M4 20V10M10 20V4M16 20v-8M22 20H2'/></svg>");
    mask-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='22' height='22' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M4 20V10M10 20V4M16 20v-8M22 20H2'/></svg>");
}

.st-key-nav_evaluation button::before {
    -webkit-mask-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='22' height='22' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M9 4h6v3H9zM6 5H5a1 1 0 0 0-1 1v14a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1V6a1 1 0 0 0-1-1h-1M8 13l2.500 2.500L16 10'/></svg>");
    mask-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='22' height='22' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M9 4h6v3H9zM6 5H5a1 1 0 0 0-1 1v14a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1V6a1 1 0 0 0-1-1h-1M8 13l2.500 2.500L16 10'/></svg>");
}

/* Main content area (.main equivalent) */
.st-key-cc_main {
    flex: 1 1 0% !important;
    min-width: 0 !important;
    padding: 28px 32px 40px !important;
}

.st-key-cc_main[data-testid="stVerticalBlock"],
.st-key-cc_main[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
.st-key-cc_main[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"] {
    gap: 0 !important;
}

/* Compact mobile nav hidden on desktop (>1000px) */
.st-key-cc_mobilenav {
    display: none !important;
}

/* Teal quick-action banner */
.st-key-cc_banner {
    margin-top: 14px !important;
    background: #9ED5D1 !important;
    color: #0B3F46 !important;
    border-radius: 16px !important;
    padding: 14px 20px !important;
}

.st-key-cc_banner[data-testid="stVerticalBlock"],
.st-key-cc_banner[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
.st-key-cc_banner[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"] {
    display: flex !important;
    flex-direction: row !important;
    justify-content: space-between !important;
    align-items: center !important;
    gap: 12px !important;
    flex-wrap: wrap !important;
}

.st-key-cc_banner [data-testid="stMarkdownContainer"] p {
    margin: 0 !important;
    font-weight: 700 !important;
    font-size: 14px !important;
    color: #0B3F46 !important;
}

.st-key-cc_banner [data-testid="stElementContainer"] {
    width: auto !important;
}

.st-key-cc_banner_btns {
    width: auto !important;
    flex: none !important;
}

.st-key-cc_banner_btns[data-testid="stVerticalBlock"],
.st-key-cc_banner_btns[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
.st-key-cc_banner_btns[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"] {
    display: flex !important;
    flex-direction: row !important;
    gap: 8px !important;
    flex-wrap: wrap !important;
    align-items: center !important;
}

.st-key-cc_banner_btns [data-testid="stElementContainer"] {
    width: auto !important;
    flex: none !important;
}

.st-key-btn_low_sample button,
.st-key-btn_high_sample button {
    font-family: Nunito, system-ui, sans-serif !important;
    font-size: 13px !important;
    font-weight: 700 !important;
    min-height: 40px !important;
    height: 40px !important;
    padding: 0 18px !important;
    border: 2px solid #9ED5D1 !important;
    border-radius: 999px !important;
    background: #fff !important;
    color: #105F68 !important;
    cursor: pointer !important;
    width: auto !important;
    white-space: nowrap !important;
    box-shadow: none !important;
}

.st-key-btn_low_sample button p,
.st-key-btn_high_sample button p {
    font-size: 13px !important;
    font-weight: 700 !important;
    margin: 0 !important;
    color: inherit !important;
}

.st-key-btn_high_sample button {
    background: #F4A261 !important;
    border-color: #F4A261 !important;
    color: #4A2500 !important;
}

.st-key-btn_low_sample button:hover,
.st-key-btn_low_sample button:focus {
    background: #F7FCFB !important;
    border-color: #63C1BB !important;
    color: #105F68 !important;
    box-shadow: none !important;
}

.st-key-btn_high_sample button:hover,
.st-key-btn_high_sample button:focus {
    background: #EE944D !important;
    border-color: #EE944D !important;
    color: #4A2500 !important;
    box-shadow: none !important;
}

/* Two-column predictor grid (.grid equivalent) */
.st-key-cc_grid {
    margin-top: 18px !important;
}

.st-key-cc_grid[data-testid="stVerticalBlock"],
.st-key-cc_grid[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
.st-key-cc_grid[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"] {
    display: grid !important;
    grid-template-columns: minmax(0, 1fr) 380px !important;
    gap: 24px !important;
    align-items: start !important;
}

/* Left & right stacks (.stack / .rside equivalents) */
.st-key-cc_lstack[data-testid="stVerticalBlock"],
.st-key-cc_lstack[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
.st-key-cc_lstack[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"],
.st-key-cc_rside[data-testid="stVerticalBlock"],
.st-key-cc_rside[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
.st-key-cc_rside[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"] {
    display: flex !important;
    flex-direction: column !important;
    gap: 18px !important;
}

.st-key-cc_rside {
    position: sticky !important;
    top: 16px !important;
    align-self: start !important;
}

/* Multi-column grids for Insights and Evaluation tabs */
[class*="st-key-cc_grid2_"] {
    margin-top: 18px !important;
}

[class*="st-key-cc_grid2_"][data-testid="stVerticalBlock"],
[class*="st-key-cc_grid2_"][data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
[class*="st-key-cc_grid2_"][data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"] {
    display: grid !important;
    grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
    gap: 18px !important;
    align-items: stretch !important;
}

.st-key-cc_grid3_kpis {
    margin-top: 18px !important;
}

.st-key-cc_grid3_kpis[data-testid="stVerticalBlock"],
.st-key-cc_grid3_kpis[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
.st-key-cc_grid3_kpis[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"] {
    display: grid !important;
    grid-template-columns: repeat(3, minmax(0, 1fr)) !important;
    gap: 18px !important;
    align-items: stretch !important;
}

/* Input & content cards (.card equivalent) */
.st-key-card_demo,
.st-key-card_med,
.st-key-card_life,
.st-key-card_result,
.st-key-card_drivers,
.st-key-card_whatif,
.st-key-card_info,
[class*="st-key-eda_card_"],
[class*="st-key-eval_card_"] {
    background: #fff !important;
    border-radius: 24px !important;
    padding: 20px 26px !important;
    box-shadow: 0 10px 30px rgba(16,95,104,.10) !important;
}

/* Keep Plotly charts cleanly clipped inside rounded Insights/Evaluation cards */
[class*="st-key-eda_card_"],
[class*="st-key-eval_card_"] {
    overflow: hidden !important;
}

.st-key-eda_card_corr,
.st-key-eval_card_table,
.st-key-eval_card_imp {
    margin-top: 18px !important;
}

.st-key-card_demo[data-testid="stVerticalBlock"],
.st-key-card_demo[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
.st-key-card_demo[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"],
.st-key-card_med[data-testid="stVerticalBlock"],
.st-key-card_med[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
.st-key-card_med[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"],
.st-key-card_life[data-testid="stVerticalBlock"],
.st-key-card_life[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
.st-key-card_life[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"],
.st-key-card_result[data-testid="stVerticalBlock"],
.st-key-card_result[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
.st-key-card_result[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"],
.st-key-card_drivers[data-testid="stVerticalBlock"],
.st-key-card_drivers[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
.st-key-card_drivers[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"],
.st-key-card_whatif[data-testid="stVerticalBlock"],
.st-key-card_whatif[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
.st-key-card_whatif[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"] {
    gap: 0 !important;
}

/* Card headings inside Streamlit cards */
.st-key-card_demo h2,
.st-key-card_med h2,
.st-key-card_life h2,
.st-key-card_result h2,
.st-key-card_drivers h2,
.st-key-card_whatif h2,
.st-key-card_info h2,
[class*="st-key-eda_card_"] h2,
[class*="st-key-eval_card_"] h2 {
    display: flex !important;
    align-items: center !important;
    margin: 0 0 4px !important;
    padding: 0 !important;
    font-family: Nunito, system-ui, sans-serif !important;
    font-size: 18px !important;
    font-weight: 800 !important;
    color: #105F68 !important;
    line-height: 1.3 !important;
}

/* Card rows (.row equivalent) */
[class*="st-key-row_"] {
    padding: 10px 0 !important;
    border-top: 1px solid #E3F0EE !important;
}

[class*="st-key-row_"][data-testid="stVerticalBlock"],
[class*="st-key-row_"][data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
[class*="st-key-row_"][data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"] {
    display: flex !important;
    flex-direction: row !important;
    align-items: center !important;
    justify-content: space-between !important;
    gap: 16px !important;
}

.st-key-row_Age,
.st-key-row_HighBP,
.st-key-row_Smoker {
    border-top: 0 !important;
}

[class*="st-key-row_"] [data-testid="stElementContainer"]:first-child {
    flex: 1 1 auto !important;
    width: auto !important;
    min-width: 0 !important;
}

[class*="st-key-row_"] [data-testid="stMarkdownContainer"] p {
    margin: 0 !important;
}

[class*="st-key-row_"] .q {
    display: block !important;
    max-width: 100% !important;
    font-size: 14px !important;
    line-height: 1.4 !important;
    color: #0B3F46 !important;
}

[class*="st-key-row_"] [data-testid="stElementContainer"]:not(:first-child),
[class*="st-key-row_"] [class*="st-key-sl_"] {
    width: auto !important;
    flex: none !important;
}

/* Slider + bold numeric readout wrapper (.sl equivalent) */
[class*="st-key-sl_"][data-testid="stVerticalBlock"],
[class*="st-key-sl_"][data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
[class*="st-key-sl_"][data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"] {
    display: flex !important;
    flex-direction: row !important;
    align-items: center !important;
    gap: 12px !important;
}

[class*="st-key-sl_"] [data-testid="stElementContainer"] {
    width: auto !important;
    flex: none !important;
}

.cc-sl-val {
    display: inline-block;
    width: 24px;
    text-align: right;
    font-family: Nunito, system-ui, sans-serif;
    font-size: 14px;
    font-weight: 700;
    color: #0B3F46;
}

/* BMI calculator drawer */
.st-key-bmi_calc_box {
    padding: 12px 16px 8px !important;
    background: #F5FBFA !important;
    border: 1px solid #E3F0EE !important;
    border-radius: 14px !important;
    margin-top: 4px !important;
    margin-bottom: 6px !important;
}

/* Selectbox restyled as reference select */
.stSelectbox {
    min-width: 200px !important;
    width: 225px !important;
}

.stSelectbox [data-baseweb="select"] > div {
    min-height: 40px !important;
    height: 40px !important;
    border: 2px solid #9ED5D1 !important;
    border-radius: 14px !important;
    background: #fff !important;
    color: #0B3F46 !important;
    font-family: Nunito, system-ui, sans-serif !important;
    font-size: 14px !important;
    padding: 0 8px 0 10px !important;
    box-shadow: none !important;
}

.stSelectbox [data-baseweb="select"] > div:focus-within {
    border-color: #2E7F84 !important;
    box-shadow: none !important;
}

.stSelectbox [data-baseweb="select"] span,
.stSelectbox [data-baseweb="select"] div,
.stSelectbox [data-baseweb="select"] input {
    color: #0B3F46 !important;
    font-family: Nunito, system-ui, sans-serif !important;
    font-size: 14px !important;
}

.stSelectbox [data-baseweb="select"] svg {
    color: #0B3F46 !important;
    fill: #0B3F46 !important;
}

/* Force white light-mode styling on BaseWeb dropdown popovers */
[data-baseweb="popover"],
[data-baseweb="popover"] > div,
[data-baseweb="popover"] [data-baseweb="menu"],
[data-baseweb="popover"] ul[role="listbox"],
[data-testid="stSelectboxVirtualDropdown"] {
    background: #fff !important;
    background-color: #fff !important;
    color: #0B3F46 !important;
}

[data-baseweb="popover"] [data-baseweb="menu"],
[data-baseweb="popover"] ul[role="listbox"] {
    border: 1px solid #C8E6E2 !important;
    border-radius: 14px !important;
    box-shadow: 0 12px 28px rgba(16,95,104,.14) !important;
    font-family: Nunito, system-ui, sans-serif !important;
}

[data-baseweb="popover"] li[role="option"],
[data-baseweb="popover"] li[role="option"] > div {
    background: #fff !important;
    background-color: #fff !important;
    color: #0B3F46 !important;
    font-family: Nunito, system-ui, sans-serif !important;
    font-size: 14px !important;
}

[data-baseweb="popover"] li[role="option"]:hover,
[data-baseweb="popover"] li[role="option"]:hover > div,
[data-baseweb="popover"] li[role="option"][aria-selected="true"],
[data-baseweb="popover"] li[role="option"][aria-selected="true"] > div {
    background: #EEF8F7 !important;
    background-color: #EEF8F7 !important;
    color: #105F68 !important;
    font-weight: 700 !important;
}

/* Radio horizontal restyled as .seg pill toggle */
[data-testid="stRadio"] > div {
    margin: 0 !important;
}

[data-testid="stRadio"] div[role="radiogroup"] {
    display: inline-flex !important;
    flex-direction: row !important;
    flex-wrap: nowrap !important;
    gap: 0 !important;
    border: 2px solid #9ED5D1 !important;
    border-radius: 999px !important;
    overflow: hidden !important;
    background: #fff !important;
    width: fit-content !important;
}

[data-testid="stRadio"] div[role="radiogroup"] > label {
    margin: 0 !important;
    padding: 0 18px !important;
    min-height: 36px !important;
    height: 36px !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    background: #fff !important;
    color: #105F68 !important;
    cursor: pointer !important;
    border-radius: 0 !important;
    gap: 0 !important;
}

/* Hide default Streamlit radio circle */
[data-testid="stRadio"] div[role="radiogroup"] > label > div:first-child {
    display: none !important;
}

[data-testid="stRadio"] div[role="radiogroup"] > label > div:last-child {
    padding: 0 !important;
    margin: 0 !important;
}

[data-testid="stRadio"] div[role="radiogroup"] > label p,
[data-testid="stRadio"] div[role="radiogroup"] > label span,
[data-testid="stRadio"] div[role="radiogroup"] > label div {
    margin: 0 !important;
    font-family: Nunito, system-ui, sans-serif !important;
    font-size: 13px !important;
    font-weight: 700 !important;
    color: #105F68 !important;
    white-space: nowrap !important;
    line-height: 1 !important;
}

[data-testid="stRadio"] div[role="radiogroup"] > label:has(input:checked) {
    background: #2E7F84 !important;
    color: #fff !important;
}

[data-testid="stRadio"] div[role="radiogroup"] > label:has(input:checked) p,
[data-testid="stRadio"] div[role="radiogroup"] > label:has(input:checked) span,
[data-testid="stRadio"] div[role="radiogroup"] > label:has(input:checked) div {
    color: #fff !important;
}

/* Number input restyled as .num */
.st-key-inp_BMI {
    width: 90px !important;
}

.st-key-inp_BMI [data-testid="stNumberInputContainer"] {
    border: 2px solid #9ED5D1 !important;
    border-radius: 14px !important;
    background: #fff !important;
    min-height: 40px !important;
    height: 40px !important;
    width: 90px !important;
    overflow: hidden !important;
    box-shadow: none !important;
}

.st-key-inp_BMI [data-testid="stNumberInputContainer"]:focus-within {
    border-color: #2E7F84 !important;
}

.st-key-inp_BMI input {
    font-family: Nunito, system-ui, sans-serif !important;
    font-size: 14px !important;
    color: #0B3F46 !important;
    background: #fff !important;
    padding: 0 12px !important;
    height: 36px !important;
    min-height: 36px !important;
}

.st-key-inp_BMI button[data-testid="stNumberInputStepDown"],
.st-key-inp_BMI button[data-testid="stNumberInputStepUp"],
.st-key-inp_BMI [data-testid="InputInstructions"] {
    display: none !important;
}

/* Calculator sub-inputs & light-teal +/- stepper buttons */
.st-key-bmi_calc_box [data-testid="stNumberInputContainer"] {
    border: 2px solid #9ED5D1 !important;
    border-radius: 14px !important;
    background: #fff !important;
    min-height: 38px !important;
    overflow: hidden !important;
    box-shadow: none !important;
}

.st-key-bmi_calc_box input {
    color: #0B3F46 !important;
    background: #fff !important;
    font-family: Nunito, system-ui, sans-serif !important;
}

.st-key-bmi_calc_box button[data-testid="stNumberInputStepDown"],
.st-key-bmi_calc_box button[data-testid="stNumberInputStepUp"] {
    background: #EEF8F7 !important;
    background-color: #EEF8F7 !important;
    color: #105F68 !important;
    border-left: 1px solid #C8E6E2 !important;
}

.st-key-bmi_calc_box button[data-testid="stNumberInputStepDown"]:hover,
.st-key-bmi_calc_box button[data-testid="stNumberInputStepUp"]:hover {
    background: #DDF0EE !important;
}

.st-key-bmi_calc_box button[data-testid="stNumberInputStepDown"] svg,
.st-key-bmi_calc_box button[data-testid="stNumberInputStepUp"] svg {
    fill: #105F68 !important;
    color: #105F68 !important;
}

.st-key-bmi_calc_box label p {
    color: #4B6B6F !important;
    font-size: 12px !important;
    font-weight: 700 !important;
}

.cc-num-readonly {
    display: inline-flex;
    align-items: center;
    width: 90px;
    min-height: 40px;
    height: 40px;
    padding: 0 12px;
    border: 2px solid #9ED5D1;
    border-radius: 14px;
    background: #F5FBFA;
    color: #0B3F46;
    font-size: 14px;
    font-weight: 700;
}

/* Sliders restyled to match .sl (teal track + thumb) */
[class*="st-key-sl_"] .stSlider {
    width: 180px !important;
    padding: 0 !important;
}

[data-testid="stSlider"] [data-baseweb="slider"] {
    padding-top: 8px !important;
    padding-bottom: 8px !important;
}

[data-testid="stSlider"] [data-baseweb="slider"] > div > div {
    background: #C8E6E2 !important;
    height: 5px !important;
    border-radius: 999px !important;
}

[data-testid="stSlider"] [data-baseweb="slider"] > div > div > div:first-child {
    background: #2E7F84 !important;
    height: 5px !important;
    border-radius: 999px !important;
}

[data-testid="stSlider"] div[role="slider"] {
    background-color: #2E7F84 !important;
    border: 2px solid #2E7F84 !important;
    width: 16px !important;
    height: 16px !important;
    box-shadow: 0 1px 4px rgba(16,95,104,.25) !important;
}

[data-testid="stSlider"] div[role="slider"]:focus,
[data-testid="stSlider"] div[role="slider"]:hover {
    box-shadow: 0 0 0 4px rgba(46,127,132,.22) !important;
}

[data-testid="stSlider"] [data-testid="stSliderThumbValue"],
[data-testid="stSlider"] [data-testid="stSliderTickBar"] {
    display: none !important;
}

/* Pill variants for Low and Elevated */
.pill.low {
    background: #ECFDF5;
    color: #059669;
    border: 1px solid #A7F3D0;
}

/* KPI metric cards on Insights tab */
.cc-metric-card {
    background: #fff;
    border-radius: 24px;
    padding: 18px 24px;
    box-shadow: 0 10px 30px rgba(16,95,104,.10);
}

.cc-metric-label {
    font-size: 13px;
    font-weight: 700;
    color: #4B6B6F;
    margin-bottom: 4px;
}

.cc-metric-value {
    font-size: 28px;
    font-weight: 800;
    color: #105F68;
    line-height: 1.2;
}

/* Soft expander styling */
[data-testid="stExpander"] {
    background: #fff !important;
    border: 1px solid #E3F0EE !important;
    border-radius: 20px !important;
    box-shadow: 0 6px 18px rgba(16,95,104,.07) !important;
    overflow: hidden !important;
}

[data-testid="stExpander"] summary {
    font-family: Nunito, system-ui, sans-serif !important;
    font-weight: 700 !important;
    color: #105F68 !important;
    font-size: 13px !important;
}

/* Alerts & tables */
[data-testid="stAlert"] {
    border-radius: 14px !important;
    margin-top: 10px !important;
}

[data-testid="stDataFrame"] {
    border-radius: 14px !important;
    overflow: hidden !important;
}

/* Responsive breakpoint matching reference @media (max-width: 1000px) */
@media (max-width: 1000px) {
    [data-testid="stMainBlockContainer"],
    .block-container {
        padding: 14px 14px 28px !important;
    }
    .st-key-cc_main {
        padding: 20px 18px 28px !important;
    }
    .st-key-cc_side {
        display: none !important;
    }
    .st-key-cc_mobilenav {
        display: block !important;
        margin-bottom: 12px !important;
    }
    .st-key-cc_mobilenav[data-testid="stVerticalBlock"],
    .st-key-cc_mobilenav[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
    .st-key-cc_mobilenav[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"] {
        display: flex !important;
        flex-direction: row !important;
        gap: 8px !important;
        flex-wrap: wrap !important;
    }
    .st-key-cc_mobilenav [data-testid="stElementContainer"] {
        width: auto !important;
        flex: none !important;
    }
    .st-key-cc_mobilenav .stButton > button {
        border-radius: 999px !important;
        border: 2px solid #9ED5D1 !important;
        background: #fff !important;
        color: #105F68 !important;
        font-family: Nunito, system-ui, sans-serif !important;
        font-weight: 700 !important;
        font-size: 13px !important;
        padding: 0 16px !important;
        min-height: 36px !important;
        height: 36px !important;
    }
    .st-key-cc_grid[data-testid="stVerticalBlock"],
    .st-key-cc_grid[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
    .st-key-cc_grid[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"],
    [class*="st-key-cc_grid2_"][data-testid="stVerticalBlock"],
    [class*="st-key-cc_grid2_"][data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
    [class*="st-key-cc_grid2_"][data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"],
    .st-key-cc_grid3_kpis[data-testid="stVerticalBlock"],
    .st-key-cc_grid3_kpis[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
    .st-key-cc_grid3_kpis[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"] {
        grid-template-columns: 1fr !important;
    }
    .st-key-cc_rside {
        position: static !important;
        order: -1 !important;
    }
    [class*="st-key-row_"][data-testid="stVerticalBlock"],
    [class*="st-key-row_"][data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
    [class*="st-key-row_"][data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"] {
        flex-wrap: wrap !important;
    }
    [class*="st-key-row_"] .q {
        max-width: 100% !important;
    }
}
/* Streamlit 1.44 wrapper-level flex/grid fixes so main fills 100% width and sidebar stretches full height */
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-cc_side),
[data-testid="stVerticalBlockBorderWrapper"]:has(> .st-key-cc_side) {
    width: 104px !important;
    min-width: 104px !important;
    max-width: 104px !important;
    flex: 0 0 104px !important;
    align-self: stretch !important;
    background: #2E7F84 !important;
}

[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-cc_side) > div {
    height: 100% !important;
    width: 100% !important;
}

[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-cc_main),
[data-testid="stVerticalBlockBorderWrapper"]:has(> .st-key-cc_main) {
    flex: 1 1 0% !important;
    min-width: 0 !important;
    width: auto !important;
}

[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-cc_main) > div,
.st-key-cc_main,
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-cc_banner),
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-cc_grid),
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-cc_lstack),
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [class*="st-key-cc_grid2_"]),
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-cc_grid3_kpis) {
    width: 100% !important;
    min-width: 0 !important;
}

[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-cc_banner_btns),
[data-testid="stVerticalBlockBorderWrapper"]:has(> .st-key-cc_banner_btns),
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [class*="st-key-sl_"]),
[data-testid="stVerticalBlockBorderWrapper"]:has(> [class*="st-key-sl_"]) {
    width: auto !important;
    flex: none !important;
}

[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-cc_rside),
[data-testid="stVerticalBlockBorderWrapper"]:has(> .st-key-cc_rside) {
    position: sticky !important;
    top: 16px !important;
    align-self: start !important;
    width: 100% !important;
}

/* Prevent question labels from ever crushing into narrow vertical columns */
[class*="st-key-row_"] [data-testid="stElementContainer"]:first-child {
    flex: 1 1 180px !important;
    min-width: 140px !important;
}

.st-key-row_BMI[data-testid="stVerticalBlock"],
.st-key-row_BMI[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"] {
    flex-wrap: wrap !important;
}

@media (max-width: 1000px) {
    [data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-cc_side),
    [data-testid="stVerticalBlockBorderWrapper"]:has(> .st-key-cc_side) {
        display: none !important;
    }
    [data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-cc_rside),
    [data-testid="stVerticalBlockBorderWrapper"]:has(> .st-key-cc_rside) {
        position: static !important;
        order: -1 !important;
    }
}

"""

# Decorative leaves SVG (exact markup from design/teal_reference.html)
LEAVES_SVG = (
    '<div class="cc-leaves" aria-hidden="true">'
    '<svg width="260" height="200" viewBox="0 0 260 200" aria-hidden="true">'
    '<path d="M260 200C230 120 170 60 90 40 80 110 140 190 260 200z" fill="#9ED5D1"/>'
    '<path d="M200 200C190 150 150 110 100 100 100 150 140 190 200 200z" fill="#63C1BB"/>'
    '<path d="M250 200C250 150 230 110 190 80 170 130 190 180 250 200z" fill="#F4A38C"/>'
    "</svg></div>"
)

# Sidebar top pulse icon (exact SVG from design/teal_reference.html)
SIDE_LOGO_SVG = (
    '<svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="#fff" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
    'style="margin-bottom:14px;display:block" aria-hidden="true">'
    '<path d="M3 12h4l2-6 4 12 2-6h6"/></svg>'
)

# Section icon chips (exact SVGs and chip colors from design/teal_reference.html)
DEMO_HEADING_HTML = (
    '<h2><span class="chip" style="background:#C8E6E2">'
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#105F68" '
    'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.500-6 8-6s8 2 8 6"/></svg>'
    "</span>Demographics and body metrics</h2>"
)

MED_HEADING_HTML = (
    '<h2><span class="chip" style="background:#9ED5D1">'
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#105F68" '
    'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M3 12h4l2-6 4 12 2-6h6"/></svg>'
    "</span>Medical history</h2>"
)

LIFE_HEADING_HTML = (
    '<h2><span class="chip" style="background:#63C1BB">'
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#105F68" '
    'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="12" cy="12" r="4"/>'
    '<path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.500 1.500M17.500 17.500 19 19M5 19l1.500-1.500M17.500 6.500 19 5"/>'
    "</svg></span>Daily lifestyle and access</h2>"
)

WARNING_TRIANGLE_SVG = (
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#B91C1C" '
    'stroke-width="2.500" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M12 3 2 21h20L12 3zM12 10v5M12 18v.5"/></svg>'
)

LOW_CHECK_SVG = (
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#059669" '
    'stroke-width="2.500" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="12" cy="12" r="9"/><path d="M8.5 12.5 11 15l4.5-5.5"/></svg>'
)

# Teal palette for Plotly charts
TEAL_PLOTLY_PALETTE = ["#C8E6E2", "#9ED5D1", "#63C1BB", "#3A9295", "#105F68"]


def inject_theme_css(active_tab: str = "predictor") -> None:
    """Inject Google Fonts, verbatim reference CSS, Streamlit adapter CSS, and active nav state."""
    nav_key_map = {
        "predictor": ("nav_predictor", "mnav_predictor"),
        "insights": ("nav_insights", "mnav_insights"),
        "evaluation": ("nav_evaluation", "mnav_evaluation"),
    }
    desktop_key, mobile_key = nav_key_map.get(active_tab, ("nav_predictor", "mnav_predictor"))
    active_nav_css = f"""
    .st-key-cc_side .st-key-{desktop_key} .stButton > button,
    .st-key-cc_side .st-key-{desktop_key} .stButton > button:hover,
    .st-key-cc_side .st-key-{desktop_key} .stButton > button:focus {{
        background: #fff !important;
        color: #105F68 !important;
        box-shadow: 0 6px 16px rgba(0,0,0,.15) !important;
    }}
    .st-key-cc_side .st-key-{desktop_key} .stButton > button p {{
        color: #105F68 !important;
    }}
    .st-key-cc_mobilenav .st-key-{mobile_key} .stButton > button,
    .st-key-cc_mobilenav .st-key-{mobile_key} .stButton > button:hover,
    .st-key-cc_mobilenav .st-key-{mobile_key} .stButton > button:focus {{
        background: #2E7F84 !important;
        border-color: #2E7F84 !important;
        color: #fff !important;
    }}
    """
    full_css = "\n".join([GOOGLE_FONTS_IMPORT, REFERENCE_CSS, STREAMLIT_ADAPTER_CSS, active_nav_css])
    st.markdown(f"<style>{full_css}</style>", unsafe_allow_html=True)


def render_leaves() -> None:
    """Render the decorative bottom-right botanical SVG."""
    st.markdown(LEAVES_SVG, unsafe_allow_html=True)


def render_header() -> None:
    """Render the main title and subtitle matching teal_reference.html."""
    st.markdown(
        '<div style="font-size:30px;font-weight:800;color:#105F68;line-height:1.2">CardioCheck AI</div>'
        '<div class="muted" style="font-size:15px">Lifestyle-based heart disease risk screener</div>',
        unsafe_allow_html=True,
    )


def render_disclaimer_strip(disclaimer_text: str) -> None:
    """Render the amber disclaimer strip matching teal_reference.html."""
    safe_text = html.escape(disclaimer_text)
    st.markdown(
        '<div style="margin-top:14px;background:#FFFBEB;border:1px solid #FDE68A;'
        'color:#92400E;border-radius:14px;padding:10px 16px;font-size:13px">'
        f"{safe_text}</div>",
        unsafe_allow_html=True,
    )


def build_result_card_html(
    prob: float,
    threshold: float,
    dataset_prev: float,
    subtitle_tag: str = "Calibrated estimate",
) -> str:
    """Build the result card HTML with dynamic ring gauge, threshold tick, and badge."""
    circumference = 477.5
    prob_clamped = max(0.0, min(1.0, prob))
    thresh_clamped = max(0.0, min(1.0, threshold))
    prob_pct = prob_clamped * 100.0
    threshold_pct = thresh_clamped * 100.0
    prev_pct = dataset_prev * 100.0
    ratio = (prob_clamped / dataset_prev) if dataset_prev > 0 else 0.0
    is_elevated = prob_clamped >= thresh_clamped

    dash_len = prob_clamped * circumference
    tick_deg = thresh_clamped * 360.0
    arc_color = "#DC2626" if is_elevated else "#059669"

    if dash_len > 0.5:
        arc_circle = (
            f'<circle cx="95" cy="95" r="76" fill="none" stroke="{arc_color}" '
            f'stroke-width="16" stroke-linecap="round" '
            f'stroke-dasharray="{dash_len:.1f} {circumference}" '
            f'transform="rotate(-90 95 95)"/>'
        )
    else:
        arc_circle = ""

    if is_elevated:
        pill_html = f'<span class="pill">{WARNING_TRIANGLE_SVG}Elevated</span>'
        thresh_phrase = (
            f"Elevated means above the screening threshold of {threshold_pct:.1f}%, "
            "tuned to catch most true cases."
        )
    else:
        pill_html = f'<span class="pill low">{LOW_CHECK_SVG}Low</span>'
        thresh_phrase = (
            f"Low means below the screening threshold of {threshold_pct:.1f}%, "
            "tuned to catch most true cases."
        )

    pct_label = f"{prob_pct:.1f}%"
    pct_font_size = 36 if len(pct_label) >= 6 else 40
    ratio_label = f"{ratio:.1f}×"

    return (
        '<div style="text-align:center">'
        '<div style="display:flex;justify-content:space-between;align-items:center">'
        f'<h2 style="margin:0">Your result</h2><span class="muted">{html.escape(subtitle_tag)}</span></div>'
        '<svg width="200" height="200" viewBox="0 0 190 190" role="img" '
        f'aria-label="Estimated {prob_pct:.1f} percent. The dark tick marks the {threshold_pct:.1f} percent screening threshold." '
        'style="margin:10px auto 0;display:block">'
        '<circle cx="95" cy="95" r="76" fill="none" stroke="#C8E6E2" stroke-width="16"/>'
        f"{arc_circle}"
        f'<line x1="95" y1="7" x2="95" y2="31" stroke="#105F68" stroke-width="4" transform="rotate({tick_deg:.1f} 95 95)"/>'
        f'<text x="95" y="106" text-anchor="middle" font-family="Nunito,sans-serif" font-size="{pct_font_size}" font-weight="800" fill="#105F68">{pct_label}</text>'
        '<text x="95" y="128" text-anchor="middle" font-family="Nunito,sans-serif" font-size="12" fill="#4B6B6F">estimated</text>'
        "</svg>"
        f'<div style="margin-top:6px">{pill_html}</div>'
        f'<div class="muted" style="margin-top:12px">How closely this profile resembles survey respondents who reported heart disease or a heart attack. The dark tick on the ring is the screening threshold, {threshold_pct:.1f}%.</div>'
        '<div style="margin-top:14px;padding:12px;background:#EEF8F7;border-radius:14px;font-size:13px;line-height:1.5;text-align:left">'
        f"Dataset average: <b>{prev_pct:.1f}%</b>. This profile is about <b>{ratio_label}</b> the average. {thresh_phrase}"
        "</div>"
        "</div>"
    )


def build_drivers_card_html(factors: list[dict[str, Any]]) -> str:
    """Build the 'What moved this score most' card HTML."""
    rows_html = []
    for fac in factors:
        label = html.escape(str(fac["label"]))
        badge = '<span class="up">Raises</span>' if fac["direction"] == "raises" else '<span class="dn">Lowers</span>'
        rows_html.append(f'<div class="fac"><span>{label}</span>{badge}</div>')

    return (
        "<h2>What moved this score most</h2>"
        '<div class="muted" style="margin-bottom:6px">Ranked by influence on the model, not shown as percentage points.</div>'
        + "".join(rows_html)
    )


def build_whatif_card_html(shifts: list[dict[str, Any]]) -> str:
    """Build the 'What could shift this?' card HTML from modifiable lifestyle shifts."""
    lower_shifts = [s for s in shifts if s["diff_pp"] > 0.05]
    if lower_shifts:
        rows_html = []
        for item in lower_shifts:
            desc = html.escape(str(item["description"]))
            diff_val = float(item["diff_pp"])
            unit = "point" if round(diff_val, 1) == 1.0 else "points"
            rows_html.append(
                f'<div class="fac"><span>{desc}</span><span class="dn">−{diff_val:.1f} {unit}</span></div>'
            )
        body_html = "".join(rows_html)
    elif shifts:
        body_html = (
            '<div class="muted" style="padding-top:8px;border-top:1px solid #E3F0EE">'
            "Modifying the remaining tracked lifestyle inputs produced minimal (&lt;0.1 percentage point) "
            "change for this specific profile.</div>"
        )
    else:
        body_html = (
            '<div class="muted" style="padding-top:8px;border-top:1px solid #E3F0EE">'
            "All tracked modifiable lifestyle habits are already set to their lower-risk categories.</div>"
        )

    return (
        "<h2>What could shift this?</h2>"
        '<div class="muted" style="margin-bottom:6px">'
        "In this dataset, profiles with these habits tend to score lower. "
        "This is an association, not a prediction of what would happen to you.</div>"
        + body_html
    )


def apply_teal_plotly_layout(fig: Any, height: int = 360) -> Any:
    """Apply consistent white background, Nunito font, and high-contrast teal axis styling."""
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        height=height,
        font={"family": "Nunito, system-ui, sans-serif", "color": "#0B3F46", "size": 13},
        title_font={"family": "Nunito, system-ui, sans-serif", "color": "#105F68", "size": 16},
        margin={"l": 24, "r": 20, "t": 52, "b": 24},
        legend={"font": {"family": "Nunito, system-ui, sans-serif", "color": "#0B3F46", "size": 12}},
        coloraxis_colorbar={
            "tickfont": {"family": "Nunito, system-ui, sans-serif", "color": "#0B3F46", "size": 12},
            "title": {"font": {"family": "Nunito, system-ui, sans-serif", "color": "#105F68", "size": 12}},
        },
    )
    fig.update_xaxes(
        automargin=True,
        gridcolor="#E3F0EE",
        linecolor="#9ED5D1",
        zerolinecolor="#C8E6E2",
        tickfont={"family": "Nunito, system-ui, sans-serif", "color": "#0B3F46", "size": 12},
        title_font={"family": "Nunito, system-ui, sans-serif", "color": "#105F68", "size": 13},
    )
    fig.update_yaxes(
        automargin=True,
        gridcolor="#E3F0EE",
        linecolor="#9ED5D1",
        zerolinecolor="#C8E6E2",
        tickfont={"family": "Nunito, system-ui, sans-serif", "color": "#0B3F46", "size": 12},
        title_font={"family": "Nunito, system-ui, sans-serif", "color": "#105F68", "size": 13},
    )
    return fig
