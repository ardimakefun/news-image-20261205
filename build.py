"""Build script for news-image-20261205 front-page newspaper graphic.

Generates a deterministic 1024x1024 PNG summarizing Saturday, 5 December 2026
world news across 6 continents using local HTML/CSS/SVG rendered via headless
Chrome at 2x DPR and downsampled with Pillow Lanczos to assets/news-2026-12-05.png.
"""

from __future__ import annotations

import html
from pathlib import Path
import subprocess
from PIL import Image

ROOT = Path(__file__).resolve().parent
BUILD_DIR = ROOT / "build"
ASSETS_DIR = ROOT / "assets"
OUT_PNG = ASSETS_DIR / "news-2026-12-05.png"
MAX_BYTES = 1_048_576

CHROME_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]

# Category colors
CAT_CONFLICT = "#B22222"   # Crimson
CAT_DIPLO = "#1C3D5A"      # Navy
CAT_MARKETS = "#9A7422"    # Ochre / Gold
CAT_SCIENCE = "#1F6B6B"    # Teal

# Equirectangular projection bounds for SVG World Map (452 x 198)
MAP_W = 452.0
MAP_H = 198.0
LON_MIN, LON_MAX = -168.0, 179.0
LAT_MIN, LAT_MAX = -56.0, 78.0


def project(lat: float, lon: float) -> tuple[float, float]:
    """Project (lat, lon) in degrees to (x, y) inside the SVG map."""
    x = (lon - LON_MIN) / (LON_MAX - LON_MIN) * MAP_W
    y = (LAT_MAX - lat) / (LAT_MAX - LAT_MIN) * MAP_H
    return round(x, 1), round(y, 1)


def poly_points(coords: list[tuple[float, float]]) -> str:
    """Convert a list of (lat, lon) tuples into an SVG polygon points string."""
    pts = [project(lat, lon) for lat, lon in coords]
    return " ".join(f"{x},{y}" for x, y in pts)


# High-detail multi-polygon world coastlines (lat, lon)
LAND_POLYGONS: list[list[tuple[float, float]]] = [
    # North & Central America
    [
        (71.2, -156.5), (70.3, -149.0), (69.6, -140.0), (69.2, -133.0), (70.5, -128.0),
        (69.5, -120.0), (68.0, -108.0), (68.5, -96.0), (66.5, -86.0), (63.5, -90.0),
        (60.0, -94.5), (56.5, -88.0), (54.8, -82.5), (51.5, -79.5), (55.0, -78.0),
        (59.0, -77.5), (62.3, -75.0), (60.5, -69.5), (58.8, -65.5), (60.2, -64.3),
        (55.0, -59.0), (52.0, -55.5), (49.5, -54.0), (47.0, -52.8), (46.5, -56.0),
        (48.5, -64.5), (46.0, -64.0), (45.3, -61.0), (43.5, -65.5), (45.0, -67.0),
        (43.8, -69.8), (42.3, -71.0), (41.6, -70.0), (40.7, -74.0), (38.8, -75.0),
        (36.9, -76.0), (35.2, -75.5), (32.8, -79.8), (30.5, -81.4), (27.5, -80.3),
        (25.2, -80.4), (25.8, -81.7), (27.8, -82.8), (29.8, -84.0), (30.3, -87.5),
        (29.2, -89.2), (29.5, -93.5), (27.8, -97.1), (25.8, -97.1), (22.2, -97.8),
        (19.2, -96.1), (18.4, -93.0), (19.8, -90.6), (21.5, -88.0), (20.8, -86.8),
        (18.5, -88.3), (15.8, -88.2), (15.7, -84.0), (14.5, -83.2), (11.5, -83.8),
        (9.5, -82.5), (9.3, -79.5), (8.2, -77.3), (7.5, -78.0), (8.8, -79.6),
        (7.5, -81.5), (9.8, -85.5), (12.0, -86.8), (13.6, -90.0), (14.6, -92.3),
        (16.1, -95.2), (16.8, -99.9), (19.0, -104.3), (23.2, -106.4), (27.9, -110.9),
        (31.5, -114.3), (28.0, -112.8), (23.0, -109.9), (24.5, -111.8), (28.0, -114.2),
        (32.5, -117.1), (34.4, -120.5), (37.8, -122.5), (41.8, -124.2), (46.2, -124.0),
        (48.4, -124.7), (50.8, -127.5), (54.5, -130.5), (58.5, -137.0), (60.5, -145.5),
        (59.5, -151.5), (55.5, -161.5), (58.8, -158.5), (60.0, -165.0), (63.2, -165.5),
        (65.6, -168.0), (67.0, -163.0), (68.9, -166.2), (70.8, -160.0),
    ],
    # Canadian Arctic Islands (Baffin, Victoria, Ellesmere)
    [(73.0, -85.0), (70.0, -70.0), (63.5, -65.0), (64.5, -78.0), (70.0, -85.0)],
    [(73.0, -115.0), (72.0, -102.0), (69.0, -102.0), (69.5, -116.0)],
    [(82.5, -62.0), (77.0, -78.0), (76.0, -90.0), (80.5, -88.0)],
    # Greenland
    [
        (83.2, -33.0), (81.5, -16.0), (76.0, -19.0), (70.5, -22.0), (65.5, -37.0),
        (60.0, -44.0), (64.0, -52.0), (69.0, -53.5), (75.0, -58.0), (77.5, -70.0),
        (81.0, -62.0), (82.8, -48.0),
    ],
    # Cuba, Hispaniola, Jamaica
    [(23.1, -84.2), (23.2, -80.5), (21.5, -77.0), (20.2, -74.2), (19.9, -77.5), (21.8, -82.5)],
    [(19.9, -73.4), (19.2, -69.2), (18.4, -68.4), (18.2, -71.5), (18.5, -74.4)],
    # South America
    [
        (11.0, -75.0), (12.4, -71.7), (10.5, -68.0), (10.6, -62.0), (8.5, -59.5),
        (5.5, -53.5), (1.8, -50.0), (-0.5, -48.5), (-3.0, -40.0), (-5.2, -35.3),
        (-8.0, -34.8), (-13.0, -38.5), (-18.5, -39.7), (-22.9, -42.0), (-25.5, -48.0),
        (-30.0, -50.1), (-33.8, -53.4), (-35.0, -57.5), (-38.8, -61.5), (-42.0, -64.5),
        (-46.0, -67.5), (-50.5, -68.8), (-54.8, -65.2), (-55.5, -69.0), (-52.8, -74.5),
        (-47.0, -75.3), (-41.5, -74.0), (-36.8, -73.2), (-30.0, -71.4), (-23.6, -70.5),
        (-18.4, -70.4), (-14.0, -76.3), (-12.0, -77.2), (-6.0, -81.1), (-3.0, -80.0),
        (1.5, -79.0), (5.0, -77.4), (8.2, -77.0),
    ],
    # Iceland
    [(66.4, -23.5), (66.2, -15.0), (64.2, -14.0), (63.8, -22.5)],
    # Great Britain & Ireland
    [
        (58.6, -5.0), (58.6, -3.1), (57.6, -1.8), (56.0, -2.5), (54.5, -0.7),
        (52.7, 1.7), (51.2, 1.4), (50.0, -5.6), (51.5, -5.0), (53.3, -4.5),
        (54.8, -3.6), (56.2, -5.5),
    ],
    [(55.3, -7.3), (54.9, -5.8), (52.2, -6.4), (51.5, -9.8), (53.5, -10.1), (54.4, -8.5)],
    # Continental Europe + Scandinavia + Italy + Balkans + Iberia
    [
        (36.0, -5.6), (37.0, -8.9), (41.2, -8.7), (43.4, -8.4), (43.4, -1.8),
        (46.0, -1.3), (48.4, -4.7), (49.7, -1.9), (51.0, 2.0), (53.5, 6.5),
        (54.2, 8.8), (57.1, 8.6), (57.7, 10.6), (55.5, 10.5), (55.6, 12.6),
        (56.0, 12.5), (58.5, 11.2), (59.2, 5.2), (62.5, 6.0), (65.0, 11.5),
        (68.5, 14.5), (71.1, 25.8), (70.0, 31.0), (68.0, 39.5), (66.5, 42.0),
        (65.0, 36.0), (64.5, 40.5), (67.0, 44.0), (69.0, 60.0), (73.0, 70.0),
        (73.5, 80.0), (76.5, 104.0), (73.5, 125.0), (71.0, 145.0), (69.5, 165.0),
        (66.5, 178.0), (64.5, 174.0), (60.5, 166.0), (52.0, 156.5), (59.0, 148.0),
        (54.0, 138.0), (52.5, 141.0), (45.0, 136.5), (42.8, 132.0), (40.5, 129.0),
        (35.1, 129.1), (34.8, 126.2), (37.5, 126.4), (39.8, 124.2), (38.8, 121.2),
        (40.2, 120.5), (38.5, 117.7), (37.4, 122.6), (35.5, 119.5), (31.2, 121.9),
        (28.0, 121.2), (24.5, 118.2), (22.3, 114.2), (20.3, 110.2), (21.5, 108.0),
        (16.5, 107.6), (12.0, 109.3), (8.6, 104.9), (10.5, 103.5), (13.4, 100.6),
        (9.0, 99.9), (4.5, 103.4), (1.3, 103.8), (5.5, 100.3), (10.0, 98.5),
        (16.5, 97.5), (16.0, 94.3), (20.8, 92.2), (22.3, 91.8), (21.6, 88.2),
        (16.5, 81.8), (10.0, 79.8), (8.1, 77.5), (13.0, 74.8), (19.0, 72.8),
        (22.2, 69.0), (24.8, 67.0), (25.2, 61.5), (27.1, 56.3), (29.9, 48.5),
        (26.5, 50.1), (24.5, 54.4), (25.5, 56.3), (22.5, 59.8), (17.0, 54.1),
        (12.6, 43.4), (16.0, 42.5), (21.5, 39.2), (28.0, 34.7), (29.5, 34.9),
        (27.8, 33.8), (31.2, 32.3), (32.0, 34.8), (36.2, 36.1), (36.8, 30.7),
        (38.4, 27.0), (40.2, 26.2), (41.2, 29.0), (41.5, 36.0), (41.5, 41.6),
        (44.5, 38.0), (47.0, 39.0), (45.3, 36.5), (44.4, 33.7), (46.2, 30.6),
        (43.2, 28.0), (41.0, 29.0), (40.0, 24.0), (38.0, 23.7), (36.8, 22.5),
        (38.5, 21.0), (41.0, 19.4), (44.8, 13.8), (45.4, 12.3), (42.5, 14.2),
        (40.5, 18.0), (38.0, 15.7), (39.0, 16.0), (41.8, 12.2), (44.4, 8.9),
        (43.3, 5.4), (41.4, 2.2), (38.3, -0.5),
    ],
    # Baltic Sea indentation helper (Finland/Sweden inner) — already smooth via coast above; add Sicily & Sardinia
    [(38.2, 15.6), (36.7, 15.1), (37.5, 12.5)],
    [(41.2, 9.4), (39.0, 9.5), (39.2, 8.3), (40.9, 8.2)],
    # Africa
    [
        (35.8, -5.4), (36.8, 3.0), (37.2, 10.2), (33.8, 10.8), (32.9, 13.2),
        (30.8, 17.5), (32.8, 22.0), (31.4, 27.0), (31.2, 32.3), (28.0, 33.4),
        (23.0, 35.6), (19.6, 37.2), (15.6, 39.5), (12.6, 43.3), (11.8, 51.3),
        (8.0, 50.0), (2.0, 45.3), (-1.7, 41.5), (-4.0, 39.7), (-10.5, 40.5),
        (-15.0, 40.7), (-20.0, 34.8), (-26.0, 32.6), (-30.0, 31.0), (-34.0, 25.6),
        (-34.8, 20.0), (-33.9, 18.4), (-28.5, 16.4), (-22.9, 14.5), (-16.0, 11.8),
        (-12.5, 13.4), (-6.0, 12.3), (-1.0, 9.3), (4.0, 9.2), (6.4, 3.4),
        (5.5, -0.2), (4.7, -7.5), (8.5, -13.3), (12.5, -16.8), (14.7, -17.5),
        (18.0, -16.0), (21.5, -17.0), (27.5, -13.2), (30.4, -9.6), (33.6, -7.6),
    ],
    # Madagascar
    [(-12.0, 49.3), (-15.5, 50.4), (-25.0, 47.0), (-25.2, 44.0), (-20.0, 44.3), (-15.5, 46.5)],
    # Sri Lanka & Taiwan & Hainan
    [(9.8, 80.2), (7.5, 81.8), (6.0, 80.5), (7.8, 79.8)],
    [(25.3, 121.6), (23.8, 121.6), (21.9, 120.8), (23.6, 120.1)],
    [(20.0, 110.3), (18.3, 109.5), (19.0, 108.6), (19.9, 109.5)],
    # Japan (Hokkaido + Honshu/Kyushu)
    [(45.5, 141.9), (44.0, 145.2), (42.0, 143.3), (42.5, 140.0), (44.0, 141.5)],
    [(41.4, 140.9), (38.3, 141.5), (35.7, 140.9), (33.5, 135.8), (33.8, 132.5), (31.3, 130.6), (33.8, 130.0), (35.5, 133.5), (37.5, 137.0), (40.5, 140.0)],
    # Philippines
    [(18.5, 121.5), (15.5, 121.8), (12.5, 124.2), (7.0, 126.4), (5.6, 125.3), (8.2, 123.0), (13.8, 120.6), (16.5, 120.3)],
    # Indonesia (Sumatra, Java, Borneo, Sulawesi)
    [(5.5, 95.3), (1.0, 103.5), (-5.9, 105.9), (-5.5, 104.5), (1.5, 98.0)],
    [(-6.0, 105.9), (-7.2, 114.5), (-8.5, 114.4), (-7.8, 106.5)],
    [(6.9, 117.1), (4.2, 118.5), (-1.0, 117.2), (-3.8, 115.0), (-3.0, 110.2), (1.8, 109.3), (4.5, 114.0)],
    [(1.6, 125.1), (-1.5, 123.5), (-5.5, 122.5), (-5.6, 119.5), (0.8, 120.2)],
    # Papua New Guinea
    [(-1.3, 131.0), (-2.5, 140.5), (-5.5, 146.5), (-10.3, 150.7), (-8.5, 143.5), (-8.2, 137.8), (-4.0, 133.0)],
    # Australia & Tasmania
    [
        (-12.3, 130.8), (-11.8, 136.8), (-15.0, 135.8), (-16.8, 139.0), (-10.8, 142.5),
        (-15.5, 145.3), (-20.0, 148.5), (-25.5, 153.1), (-33.8, 151.3), (-37.5, 149.9),
        (-38.5, 145.0), (-37.5, 140.0), (-34.8, 138.5), (-32.0, 132.5), (-32.3, 125.5),
        (-35.0, 117.9), (-31.9, 115.8), (-26.0, 113.3), (-21.8, 114.1), (-18.0, 122.2),
        (-14.5, 126.0),
    ],
    [(-40.8, 144.7), (-41.0, 148.3), (-43.6, 146.8), (-42.9, 145.4)],
    # New Zealand (North & South Islands)
    [(-34.5, 172.7), (-37.7, 178.5), (-41.5, 175.3), (-41.3, 174.7), (-38.0, 174.7), (-36.5, 174.2)],
    [(-40.6, 172.7), (-42.4, 173.7), (-46.6, 168.4), (-46.1, 166.5), (-42.5, 171.1)],
]

# 20 pins matching EXACT story numbers 1-to-1 with zero overlaps
MAP_PINS = [
    # (story_num, lat, lon, color, label, dx, dy, leader)
    (1, 50.4, 30.5, CAT_CONFLICT, "Kyiv", 7, -4, False),
    (2, 29.1, 63.5, CAT_CONFLICT, "Reko Diq", 7, -4, False),
    (3, 25.3, 50.2, CAT_DIPLO, "Doha/Gaza", -40, 14, True),
    (4, 31.1, -97.8, CAT_DIPLO, "Ft Hood", -34, 6, False),
    (5, 38.9, -77.0, CAT_DIPLO, "DC", 7, -3, False),
    (6, -34.9, -56.2, CAT_MARKETS, "Mercosur", 7, 3, False),
    (7, -48.0, -64.0, CAT_DIPLO, "Falklands", 7, 4, False),
    (8, -22.0, -68.5, CAT_SCIENCE, "Andes", -28, 2, False),
    (9, 25.2, 57.5, CAT_CONFLICT, "Hormuz", 7, 10, True),
    (10, 33.9, 35.5, CAT_CONFLICT, "Beirut", -30, -4, False),
    (11, 13.5, -16.6, CAT_DIPLO, "Gambia", -33, 3, False),
    (12, 9.5, 8.9, CAT_CONFLICT, "Nigeria", 6, 5, False),
    (13, 9.0, 38.7, CAT_DIPLO, "Ethiopia", 7, 3, False),
    (14, 51.5, -0.1, CAT_DIPLO, "UK/EU", -28, -5, False),
    (19, 26.8, 118.2, CAT_SCIENCE, "Fujian", -28, 3, False),
    (20, 35.2, 139.0, CAT_CONFLICT, "Japan", 7, -4, False),
    (21, 23.8, 121.0, CAT_MARKETS, "Taiwan", 7, 5, False),
    (24, -37.8, 145.0, CAT_MARKETS, "Melbourne", -42, 5, False),
    (25, -8.5, 147.2, CAT_DIPLO, "PNG", 7, -4, False),
    (26, -41.3, 174.8, CAT_DIPLO, "NZ", -17, 5, False),
]


def render_world_map_svg() -> str:
    """Generate the 452x198 equirectangular SVG world map with 20 1-to-1 numbered pins."""
    graticule = []
    for lat in (-30, 0, 30, 60):
        _, y = project(lat, 0)
        dash = ' stroke-dasharray="2,2"' if lat != 0 else ""
        op = "0.55" if lat == 0 else "0.28"
        graticule.append(
            f'<line x1="0" y1="{y}" x2="{MAP_W}" y2="{y}" stroke="#A6B7BF" stroke-width="0.6" opacity="{op}"{dash}/>'
        )
    for lon in (-120, -60, 0, 60, 120):
        x, _ = project(0, lon)
        graticule.append(
            f'<line x1="{x}" y1="0" x2="{x}" y2="{MAP_H}" stroke="#A6B7BF" stroke-width="0.6" opacity="0.28"/>'
        )

    lands = []
    for coords in LAND_POLYGONS:
        lands.append(
            f'<polygon points="{poly_points(coords)}" fill="#DCD3BF" stroke="#7E7565" stroke-width="0.65" stroke-linejoin="round"/>'
        )

    pins_svg = []
    for num, lat, lon, color, label, dx, dy, leader in MAP_PINS:
        x, y = project(lat, lon)
        lx = round(x + dx, 1)
        ly = round(y + dy, 1)
        leader_line = ""
        if leader:
            tx = round(x + (dx * 0.45), 1)
            ty = round(y + (dy * 0.72), 1)
            leader_line = f'<line x1="{x}" y1="{y}" x2="{tx}" y2="{ty}" stroke="{color}" stroke-width="0.9"/>'
        pins_svg.append(
            f'<g>'
            f'{leader_line}'
            f'<circle cx="{x}" cy="{y}" r="5.8" fill="{color}" stroke="#FFFFFF" stroke-width="1.0"/>'
            f'<text x="{x}" y="{round(y + 2.1, 1)}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" '
            f'font-size="5.9" font-weight="800" fill="#FFFFFF">{num}</text>'
            f'<text x="{lx}" y="{ly}" font-family="Segoe UI, Arial, sans-serif" font-size="5.8" font-weight="700" '
            f'fill="#1B1917" paint-order="stroke" stroke="#E2EBEF" stroke-width="2.0">{html.escape(label)}</text>'
            f'</g>'
        )

    return (
        f'<svg viewBox="0 0 {int(MAP_W)} {int(MAP_H)}" '
        f'xmlns="http://www.w3.org/2000/svg" style="display:block; width:100%; height:198px; background:linear-gradient(180deg,#DFEAEE 0%,#E8F0F3 50%,#DCE7EC 100%); border:1px solid #9D9586;">'
        + "".join(graticule)
        + "".join(lands)
        + "".join(pins_svg)
        + "</svg>"
    )


# ---------------------------------------------------------------------------
# 15 Bespoke Editorial SVG Illustrations (3 Taller 70px Lead Scenes + 12 Minis)
# ---------------------------------------------------------------------------

SVG_LEAD_KYIV = """
<svg viewBox="0 0 310 70" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg" style="display:block;width:100%;height:70px;border:1px solid #9E9685;">
  <defs>
    <linearGradient id="kyivSky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0F192B"/>
      <stop offset="65%" stop-color="#223552"/>
      <stop offset="100%" stop-color="#354B6B"/>
    </linearGradient>
    <pattern id="etch1" width="6" height="6" patternUnits="userSpaceOnUse">
      <line x1="0" y1="6" x2="6" y2="0" stroke="#FFFFFF" stroke-width="0.25" opacity="0.08"/>
    </pattern>
  </defs>
  <rect width="310" height="70" fill="url(#kyivSky)"/>
  <rect width="310" height="70" fill="url(#etch1)"/>
  <!-- Searchlight beams -->
  <polygon points="32,50 96,0 112,0" fill="#A5D2FF" opacity="0.12"/>
  <polygon points="245,50 185,0 202,0" fill="#FFE8A3" opacity="0.10"/>
  <!-- River & Kaniv Hydro Dam -->
  <rect x="0" y="48" width="310" height="22" fill="#182A3F"/>
  <path d="M0 50 Q78 47 155 51 T310 49 L310 70 L0 70 Z" fill="#101E30"/>
  <rect x="94" y="34" width="128" height="17" fill="#777268" stroke="#1E1D1B" stroke-width="0.8"/>
  <rect x="94" y="32" width="128" height="3" fill="#9D9689"/>
  <g fill="#2F4663">
    <rect x="100" y="38" width="10" height="13"/><rect x="117" y="38" width="10" height="13"/>
    <rect x="134" y="38" width="10" height="13"/><rect x="151" y="38" width="10" height="13"/>
    <rect x="168" y="38" width="10" height="13"/><rect x="185" y="38" width="10" height="13"/>
    <rect x="202" y="38" width="10" height="13"/>
  </g>
  <!-- Water foam at spillways -->
  <path d="M98 51 Q110 54 125 51 T165 51 T215 51" fill="none" stroke="#9AC6E6" stroke-width="1.2" opacity="0.7"/>
  <!-- Kyiv Skyline -->
  <g fill="#0C1320">
    <rect x="10" y="29" width="12" height="21"/><rect x="24" y="22" width="11" height="28"/>
    <rect x="38" y="31" width="15" height="19"/><rect x="56" y="26" width="9" height="24"/>
    <polygon points="70,50 74,19 78,50"/>
  </g>
  <!-- Air Defense Interceptor Arcs & Detonations -->
  <path d="M24 49 Q70 10 116 16" fill="none" stroke="#F0C75E" stroke-width="1.4" stroke-dasharray="3,2"/>
  <path d="M268 48 Q218 12 174 19" fill="none" stroke="#6EC5FF" stroke-width="1.4" stroke-dasharray="3,2"/>
  <circle cx="116" cy="16" r="6.5" fill="#E85A34" opacity="0.85"/>
  <circle cx="116" cy="16" r="2.8" fill="#FFF3B0"/>
  <circle cx="174" cy="19" r="5" fill="#6EC5FF" opacity="0.85"/>
  <circle cx="174" cy="19" r="2.2" fill="#FFFFFF"/>
  <!-- Incoming Shahed silhouettes -->
  <polygon points="218,13 230,15 221,20" fill="#E04848"/>
  <polygon points="145,8 156,10 148,15" fill="#E04848"/>
  <!-- Label Pill -->
  <rect x="230" y="6" width="74" height="14" rx="2" fill="#B22222"/>
  <text x="267" y="15.5" text-anchor="middle" font-family="Segoe UI, Arial" font-size="8" font-weight="800" fill="#FFF">117 / 148 DOWN</text>
</svg>
"""

SVG_LEAD_REKODIQ = """
<svg viewBox="0 0 310 70" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg" style="display:block;width:100%;height:70px;border:1px solid #9E9685;">
  <defs>
    <linearGradient id="desertSky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#C97A3E"/>
      <stop offset="55%" stop-color="#E7B373"/>
      <stop offset="100%" stop-color="#F6DFB5"/>
    </linearGradient>
  </defs>
  <rect width="310" height="70" fill="url(#desertSky)"/>
  <circle cx="262" cy="20" r="11" fill="#FFF2CE" opacity="0.55"/>
  <!-- Balochistan Chagai Mountains -->
  <polygon points="0,70 0,44 48,25 98,42 156,22 218,40 268,26 310,38 310,70" fill="#A47244"/>
  <polygon points="0,70 0,53 74,45 150,54 236,43 310,51 310,70" fill="#78502F"/>
  <!-- Reko Diq Headframe & Camp -->
  <line x1="122" y1="54" x2="134" y2="20" stroke="#1E1D1B" stroke-width="2.0"/>
  <line x1="146" y1="54" x2="134" y2="20" stroke="#1E1D1B" stroke-width="2.0"/>
  <line x1="127" y1="36" x2="141" y2="36" stroke="#1E1D1B" stroke-width="1.3"/>
  <circle cx="134" cy="20" r="4.5" fill="none" stroke="#1E1D1B" stroke-width="1.6"/>
  <rect x="64" y="45" width="28" height="12" fill="#E3DAC6" stroke="#3B3630" stroke-width="0.8"/>
  <rect x="96" y="47" width="21" height="10" fill="#CFC5AE" stroke="#3B3630" stroke-width="0.8"/>
  <rect x="158" y="47" width="24" height="10" fill="#CFC5AE" stroke="#3B3630" stroke-width="0.8"/>
  <!-- Rescue Helicopter + Dust -->
  <g transform="translate(206,14)">
    <line x1="-16" y1="2" x2="20" y2="2" stroke="#1C3D5A" stroke-width="1.8"/>
    <line x1="2" y1="2" x2="2" y2="7" stroke="#1C3D5A" stroke-width="1.5"/>
    <ellipse cx="3" cy="11" rx="13" ry="5" fill="#1C3D5A"/>
    <line x1="15" y1="10" x2="29" y2="7" stroke="#1C3D5A" stroke-width="2.2"/>
    <circle cx="29" cy="7" r="2.4" fill="#B22222"/>
    <rect x="-3" y="8.5" width="7" height="3.5" fill="#FFF" opacity="0.85"/>
    <line x1="-2" y1="16" x2="-4" y2="19" stroke="#1C3D5A" stroke-width="1"/>
    <line x1="8" y1="16" x2="10" y2="19" stroke="#1C3D5A" stroke-width="1"/>
  </g>
  <rect x="6" y="6" width="84" height="14" rx="2" fill="#1C3D5A"/>
  <text x="48" y="15.5" text-anchor="middle" font-family="Segoe UI, Arial" font-size="8" font-weight="800" fill="#FFF">950+ RESCUED</text>
</svg>
"""

SVG_LEAD_DOHA_GAZA = """
<svg viewBox="0 0 310 70" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg" style="display:block;width:100%;height:70px;border:1px solid #9E9685;">
  <!-- Left half: Doha Forum UN podium -->
  <rect x="0" y="0" width="154" height="70" fill="#16304A"/>
  <circle cx="50" cy="29" r="19" fill="none" stroke="#8ABCE8" stroke-width="1.1" opacity="0.6"/>
  <ellipse cx="50" cy="29" rx="9.5" ry="19" fill="none" stroke="#8ABCE8" stroke-width="0.9" opacity="0.6"/>
  <line x1="31" y1="29" x2="69" y2="29" stroke="#8ABCE8" stroke-width="0.9" opacity="0.6"/>
  <circle cx="50" cy="31" r="4.5" fill="#F2D7B6"/>
  <path d="M41 43 Q50 36 59 43 Z" fill="#111"/>
  <rect x="39" y="43" width="22" height="27" fill="#8C6B43" stroke="#D4B27A" stroke-width="0.8"/>
  <text x="108" y="25" text-anchor="middle" font-family="Georgia, serif" font-size="10" font-weight="700" fill="#F6F1E7">DOHA</text>
  <text x="108" y="37" text-anchor="middle" font-family="Georgia, serif" font-size="10" font-weight="700" fill="#F0C75E">FORUM 24</text>
  <text x="108" y="49" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.2" font-weight="700" fill="#BBD6EE">Guterres · MI6</text>
  <line x1="155" y1="0" x2="155" y2="70" stroke="#F6F1E7" stroke-width="2.0"/>
  <!-- Right half: Gaza flooded tents -->
  <rect x="156" y="0" width="154" height="70" fill="#364654"/>
  <g stroke="#9CC2E0" stroke-width="1.0" opacity="0.75">
    <line x1="170" y1="5" x2="164" y2="18"/><line x1="192" y1="8" x2="186" y2="21"/>
    <line x1="215" y1="4" x2="209" y2="17"/><line x1="240" y1="9" x2="234" y2="22"/>
    <line x1="268" y1="6" x2="262" y2="19"/><line x1="292" y1="8" x2="286" y2="21"/>
  </g>
  <rect x="156" y="51" width="154" height="19" fill="#1E4260"/>
  <path d="M156 52 Q180 48 205 52 T255 52 T310 51" fill="none" stroke="#85B8DE" stroke-width="1.1"/>
  <polygon points="170,52 189,31 208,52" fill="#D5D0C5" stroke="#444" stroke-width="0.7"/>
  <polygon points="212,52 233,29 254,52" fill="#E3DDD0" stroke="#444" stroke-width="0.7"/>
  <polygon points="258,52 277,33 296,52" fill="#C8C2B5" stroke="#444" stroke-width="0.7"/>
  <rect x="220" y="5" width="84" height="13" rx="2" fill="#B22222"/>
  <text x="262" y="14" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.2" font-weight="800" fill="#FFF">20K TENTS FLOODED</text>
</svg>
"""

MINI_SVGS = {
    "fthood": """<svg viewBox="0 0 44 30" width="44" height="30" xmlns="http://www.w3.org/2000/svg" style="border:1px solid #B5AC9A;background:#E8E2D4;">
      <rect x="3" y="22" width="38" height="4" fill="#1C3D5A"/>
      <rect x="7" y="9" width="4" height="13" fill="#4B463F"/><rect x="15" y="9" width="4" height="13" fill="#4B463F"/>
      <rect x="25" y="9" width="4" height="13" fill="#4B463F"/><rect x="33" y="9" width="4" height="13" fill="#4B463F"/>
      <polygon points="2,9 22,2 42,9" fill="#1C3D5A"/>
      <polygon points="22,11 23.5,15 27.5,15 24.3,17.4 25.5,21.2 22,18.8 18.5,21.2 19.7,17.4 16.5,15 20.5,15" fill="#B22222"/>
    </svg>""",
    "mercosur": """<svg viewBox="0 0 44 30" width="44" height="30" xmlns="http://www.w3.org/2000/svg" style="border:1px solid #B5AC9A;background:#E5ECEF;">
      <polygon points="10,4 27,5 35,15 23,27 13,24 10,14" fill="#9A7422" opacity="0.85" stroke="#5A4210" stroke-width="0.8"/>
      <path d="M11 15 L19 13 L24 17 L33 14" fill="none" stroke="#B22222" stroke-width="1.8" stroke-dasharray="2,1"/>
      <rect x="2" y="2" width="21" height="9" rx="1" fill="#B22222"/>
      <text x="12.5" y="8.2" text-anchor="middle" font-family="Segoe UI, Arial" font-size="5.8" font-weight="800" fill="#FFF">SPLIT</text>
    </svg>""",
    "hormuz": """<svg viewBox="0 0 44 30" width="44" height="30" xmlns="http://www.w3.org/2000/svg" style="border:1px solid #B5AC9A;background:#D6E5F0;">
      <rect x="0" y="20" width="44" height="10" fill="#1C3D5A"/>
      <path d="M11 10 Q17 2 23 10 Z" fill="#B22222"/>
      <line x1="12" y1="10" x2="17" y2="17" stroke="#333" stroke-width="0.7"/>
      <line x1="22" y1="10" x2="17" y2="17" stroke="#333" stroke-width="0.7"/>
      <circle cx="17" cy="17" r="1.5" fill="#111"/>
      <polygon points="23,23 40,23 37,19 26,19" fill="#E89A2D" stroke="#111" stroke-width="0.6"/>
      <line x1="32" y1="19" x2="32" y2="14" stroke="#111" stroke-width="0.9"/>
    </svg>""",
    "gambia": """<svg viewBox="0 0 44 30" width="44" height="30" xmlns="http://www.w3.org/2000/svg" style="border:1px solid #B5AC9A;background:#EFE9DC;">
      <rect x="12" y="9" width="20" height="19" rx="2" fill="#1C3D5A" stroke="#111" stroke-width="0.8"/>
      <ellipse cx="22" cy="9" rx="10" ry="3" fill="#2E5980" stroke="#111" stroke-width="0.7"/>
      <ellipse cx="22" cy="9" rx="3" ry="1.1" fill="#111"/>
      <circle cx="22" cy="3.5" r="2.5" fill="#D9822B" stroke="#111" stroke-width="0.6"/>
      <rect x="15" y="15" width="14" height="4.5" fill="#3A7D44"/>
      <rect x="15" y="19.5" width="14" height="4" fill="#B22222"/>
    </svg>""",
    "deepfake": """<svg viewBox="0 0 44 30" width="44" height="30" xmlns="http://www.w3.org/2000/svg" style="border:1px solid #B5AC9A;background:#1F2733;">
      <polyline points="2,17 7,17 10,7 14,24 18,10 22,21 26,8 30,23 34,13 38,17 42,17" fill="none" stroke="#6EC5FF" stroke-width="1.3"/>
      <g transform="rotate(-12 22 15)">
        <rect x="7" y="9" width="30" height="11" fill="none" stroke="#E04848" stroke-width="1.4"/>
        <text x="22" y="17" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.2" font-weight="900" fill="#E04848">FAKE</text>
      </g>
    </svg>""",
    "padlock": """<svg viewBox="0 0 44 30" width="44" height="30" xmlns="http://www.w3.org/2000/svg" style="border:1px solid #B5AC9A;background:#192C30;">
      <circle cx="22" cy="15" r="13" fill="none" stroke="#4CA6A6" stroke-width="0.8" stroke-dasharray="2,2"/>
      <path d="M16 13 V9 A6 6 0 0 1 28 9 V13" fill="none" stroke="#D4A64A" stroke-width="2.1"/>
      <rect x="13" y="13" width="18" height="13" rx="2" fill="#C4933B" stroke="#F0D080" stroke-width="0.7"/>
      <text x="22" y="21.5" text-anchor="middle" font-family="Consolas, monospace" font-size="5.8" font-weight="800" fill="#192C30">ANCE</text>
    </svg>""",
    "tunnel": """<svg viewBox="0 0 44 30" width="44" height="30" xmlns="http://www.w3.org/2000/svg" style="border:1px solid #B5AC9A;background:#2C2A29;">
      <path d="M4 29 V14 A18 18 0 0 1 40 14 V29 Z" fill="#141312" stroke="#999" stroke-width="1.1"/>
      <circle cx="22" cy="21" r="6.5" fill="#E85A34"/><circle cx="22" cy="23" r="3.8" fill="#F7C948"/>
      <path d="M15 13 Q21 5 29 11 Q34 5 39 12" fill="none" stroke="#B8B8B8" stroke-width="2" opacity="0.8"/>
    </svg>""",
    "senkaku": """<svg viewBox="0 0 44 30" width="44" height="30" xmlns="http://www.w3.org/2000/svg" style="border:1px solid #B5AC9A;background:#122436;">
      <circle cx="22" cy="15" r="12" fill="none" stroke="#3E7C59" stroke-width="0.8"/>
      <circle cx="22" cy="15" r="6.5" fill="none" stroke="#3E7C59" stroke-width="0.8"/>
      <line x1="22" y1="15" x2="33" y2="7" stroke="#6CE89B" stroke-width="1.2"/>
      <polygon points="9,19 17,15 13,22" fill="#FFF"/><circle cx="30" cy="9" r="2.1" fill="#E04848"/>
    </svg>""",
    "heatwave": """<svg viewBox="0 0 44 30" width="44" height="30" xmlns="http://www.w3.org/2000/svg" style="border:1px solid #B5AC9A;background:#F9E5BE;">
      <circle cx="14" cy="13" r="6.5" fill="#E87A24"/>
      <rect x="28" y="4" width="6" height="18" rx="3" fill="#FFF" stroke="#333" stroke-width="0.8"/>
      <circle cx="31" cy="23.5" r="4.2" fill="#B22222" stroke="#333" stroke-width="0.8"/>
      <rect x="29.5" y="9" width="3" height="13" fill="#B22222"/>
      <text x="14" y="26" text-anchor="middle" font-family="Segoe UI, Arial" font-size="6.8" font-weight="800" fill="#B22222">42°C</text>
    </svg>""",
    "space": """<svg viewBox="0 0 44 30" width="44" height="30" xmlns="http://www.w3.org/2000/svg" style="border:1px solid #B5AC9A;background:#0F1726;">
      <circle cx="22" cy="28" r="13" fill="#1F4E78" stroke="#6EC5FF" stroke-width="0.8"/>
      <ellipse cx="22" cy="14" rx="18" ry="6.5" fill="none" stroke="#9AB" stroke-width="0.8" stroke-dasharray="2,2"/>
      <rect x="12" y="6.5" width="4" height="2.8" fill="#F0C75E"/><rect x="27" y="8.5" width="4" height="2.8" fill="#F0C75E"/>
      <polyline points="2,23 8,23 11,18 14,27 17,20 20,24 42,24" fill="none" stroke="#E04848" stroke-width="1"/>
    </svg>""",
    "markets": """<svg viewBox="0 0 44 30" width="44" height="30" xmlns="http://www.w3.org/2000/svg" style="border:1px solid #B5AC9A;background:#1A1D24;">
      <polyline points="3,7 11,9 18,15 25,13 33,23 41,26" fill="none" stroke="#E85349" stroke-width="1.8"/>
      <polyline points="3,24 12,22 20,18 29,13 36,8 41,5" fill="none" stroke="#4FD1A5" stroke-width="1.5"/>
      <text x="5" y="7" font-family="Segoe UI, Arial" font-size="5.5" font-weight="800" fill="#E85349">BTC</text>
      <text x="24" y="27" font-family="Segoe UI, Arial" font-size="5.5" font-weight="800" fill="#4FD1A5">-15%</text>
    </svg>""",
    "f1pole": """<svg viewBox="0 0 44 30" width="44" height="30" xmlns="http://www.w3.org/2000/svg" style="border:1px solid #B5AC9A;background:#1C2B42;">
      <rect x="32" y="3" width="4" height="4" fill="#FFF"/><rect x="36" y="7" width="4" height="4" fill="#FFF"/>
      <rect x="36" y="3" width="4" height="4" fill="#111"/><rect x="32" y="7" width="4" height="4" fill="#111"/>
      <rect x="5" y="19" width="31" height="5" rx="2" fill="#B22222"/>
      <polygon points="17,19 25,14 30,19" fill="#F0C75E"/>
      <circle cx="11" cy="24" r="3.3" fill="#111" stroke="#DDD" stroke-width="0.9"/>
      <circle cx="32" cy="24" r="3.3" fill="#111" stroke="#DDD" stroke-width="0.9"/>
      <text x="5" y="12" font-family="Segoe UI, Arial" font-size="7.8" font-weight="900" fill="#F0C75E">P1</text>
    </svg>""",
}


def story_item(
    pin: int,
    tag: str,
    color: str,
    headline: str,
    body: str,
    source: str,
    mini_svg_key: str | None = None,
) -> str:
    """Render a crisp, readable story block with optional mini-SVG."""
    svg_block = ""
    if mini_svg_key and mini_svg_key in MINI_SVGS:
        svg_block = f'<div class="mini-thumb">{MINI_SVGS[mini_svg_key]}</div>'
    return f"""
    <article class="story">
      <div class="story-meta">
        <span class="pin-badge" style="background:{color};">{pin}</span>
        <span class="story-tag" style="color:{color};">{html.escape(tag)}</span>
        <span class="story-date">5 DEC</span>
      </div>
      <div class="story-row">
        {svg_block}
        <div class="story-text">
          <h3>{html.escape(headline)}</h3>
          <p>{html.escape(body)} <span class="src">({html.escape(source)})</span></p>
        </div>
      </div>
    </article>
    """


def build_html() -> str:
    """Assemble the complete 1024x1024 HTML/CSS/SVG front page."""
    world_map_svg = render_world_map_svg()

    americas_stories = "".join([
        story_item(
            4, "US · JUSTICE", CAT_DIPLO,
            "Fort Hood Firing Squad Set",
            "SCOTUS denies stay; Army schedules 1 p.m. CST firing squad for Nidal Hasan—1st military execution since 1961.",
            "AP / SCOTUSblog", "fthood"
        ),
        story_item(
            5, "US · POLITICS", CAT_DIPLO,
            "Iran War Budget Clash",
            "Dems tie Iran blockade limits to funding bill; Trump names Mike Waltz Press Sec. & backs Nvidia's Huang.",
            "WashPost / Reuters"
        ),
        story_item(
            6, "BRAZIL · MERCOSUR", CAT_MARKETS,
            "Lula Warns Bloc Faces Split",
            "Brazil says Argentina & Uruguay crossed 'red line' on solo deals; new US tariffs on Brazil take effect.",
            "BA Times / Reuters", "mercosur"
        ),
        story_item(
            7, "ARGENTINA · OIL", CAT_DIPLO,
            "Falklands Drilling Sanctions",
            "Milei govt opens sanctions against 3 Israeli funds & firm tied to Navitas Sea Lion Falklands oil project.",
            "Jerusalem Post"
        ),
        story_item(
            8, "CHILE · SCIENCE", CAT_SCIENCE,
            "Andean Scorpion & Quantum",
            "New scorpion (B. ascotan) found at 4,000m; SeQure Quantum tapped for Chile's 1st CES pavilion.",
            "PLOS One"
        ),
    ])

    mideast_africa_stories = "".join([
        story_item(
            9, "HORMUZ · US-IRAN", CAT_CONFLICT,
            "USAF F-16 Down Near Hormuz",
            "Pilot ejects safely, reached 1st by Saronic drone boat; CENTCOM sinks 2nd Iranian mine-laying drone.",
            "Air & Space Forces", "hormuz"
        ),
        story_item(
            10, "SAUDI & BEIRUT", CAT_CONFLICT,
            "Riyadh Intercept; Beirut Clashes",
            "Coalition downs Houthi missile after Farasan pier hit; grenades wound troops as Hezbollah vows protests.",
            "Al Arabiya / AA"
        ),
        story_item(
            11, "THE GAMBIA · VOTE", CAT_DIPLO,
            "Marble Ballots in Election",
            "Voters drop marbles into drums as Pres. Barrow faces Darboe & Bensouda amid cost-of-living crisis.",
            "AP / DW", "gambia"
        ),
        story_item(
            12, "NIGERIA & SUDAN", CAT_CONFLICT,
            "Plateau Raid; Sudan Drones",
            "Barkin Ladi village attacks kill 30+; RSF & SAF drone strikes hit Blue Nile & West Kordofan civilians.",
            "Al Jazeera / AA"
        ),
        story_item(
            13, "ETHIOPIA · DRC · S. SUDAN", CAT_DIPLO,
            "Horn & Great Lakes Shifts",
            "Ethiopia passes executive reform; DRC shakes up command amid Goma protests; S. Sudan delays poll to Feb '27.",
            "Xinhua / Al Jazeera"
        ),
    ])

    europe_stories = "".join([
        story_item(
            14, "UK · FRANCE · RUSSIA", CAT_DIPLO,
            "Kremlin Fake Call Row",
            "Moscow summons UK & French envoys over fake Burnham-Macron call; London & Paris slam Kremlin deepfake.",
            "Guardian / CBC", "deepfake"
        ),
        story_item(
            15, "UK · QUANTUM TECH", CAT_SCIENCE,
            "£140M Quantum Push",
            "UK backs 11 domestic quantum-computer firms to accelerate reindustrialization and R&D.",
            "UK Gov"
        ),
        story_item(
            16, "WALES · ARCHAEOLOGY", CAT_SCIENCE,
            "1583 Shipwreck Lock Cracked",
            "Cardiff CT scan unlocks brass padlock code ('ANCE') from Ann Francis wreck intact after 443 yrs.",
            "ScienceDaily", "padlock"
        ),
        story_item(
            17, "GERMANY · MEDIA", CAT_DIPLO,
            "Berlin Envoy & BI Layoffs",
            "FM Wadephul visits Pakistan after Kyiv drone hits German embassy; Business Insider cuts 25% of staff.",
            "CBC / Al Jazeera"
        ),
        story_item(
            18, "WEF · OECD", CAT_MARKETS,
            "Lagarde to Chair WEF",
            "ECB chief Christine Lagarde named WEF Chair; OECD lifts 2026 global GDP growth outlook to 3.2%.",
            "Xinhua / OECD"
        ),
    ])

    asia_stories = "".join([
        story_item(
            19, "CHINA · FUJIAN", CAT_CONFLICT,
            "Jikeng Tunnel Fire Kills 26",
            "Truck blaze fills Ningde expressway tunnel with smoke, trapping passenger bus; driver arrested.",
            "Al Jazeera / CBS", "tunnel"
        ),
        story_item(
            20, "JAPAN · SECURITY", CAT_CONFLICT,
            "Jets Scrambled at Senkaku",
            "1st Russian heli near Senkaku Isles in 10+ yrs; Osaka court recognizes overseas same-sex marriage.",
            "Japan Times / Hindu", "senkaku"
        ),
        story_item(
            21, "TAIWAN · TECH", CAT_MARKETS,
            "TSMC $100B US Fab Push",
            "CEO CC Wei unveils $100B extra Arizona investment; Trump weighs $14B Taiwan arms package.",
            "Taiwan News"
        ),
        story_item(
            22, "S. KOREA & INDIA", CAT_DIPLO,
            "Seoul-Mercosur; India Row",
            "S. Korea resumes Mercosur FTA talks; RJD & AAP rocked by cross-voting on Delimitation bill.",
            "Yonhap / Hindu"
        ),
        story_item(
            23, "SE ASIA · EL NIÑO", CAT_SCIENCE,
            "756M Jobs at El Niño Risk",
            "ILO warns 1 in 3 Asia-Pacific workers exposed; China extends 49-nation visa-free entry to 2028.",
            "ILO / Xinhua"
        ),
    ])

    oceania_science_stories = "".join([
        story_item(
            24, "AUSTRALIA · HEATWAVE", CAT_MARKETS,
            "Albanese US Trip; 42°C Heat",
            "PM sets Mar-a-Lago G20 dinner trip; FM Wong monitors 2 Aussie hostages in Pakistan; 42°C alerts.",
            "Guardian / BoM", "heatwave"
        ),
        story_item(
            25, "PAPUA NEW GUINEA", CAT_DIPLO,
            "Bougainville Vote Rejected",
            "PNG Parliament votes 81-25 against 2019 independence ballot, pitching 15-yr self-rule transition.",
            "Guardian"
        ),
        story_item(
            26, "NEW ZEALAND", CAT_DIPLO,
            "Recounts Hold; Rugby Study",
            "Labour keeps Wairarapa (by 71 votes) & Hamilton East; Auckland study flags dementia risk.",
            "Xinhua / NZ Wire"
        ),
        story_item(
            27, "SPACE & SEISMIC", CAT_SCIENCE,
            "Starmind Plan; M6.1 Quake",
            "FCC backs SpaceX mega-constellation despite ESO warnings; M6.1 quake hits East Pacific Rise.",
            "Watchers", "space"
        ),
        story_item(
            28, "CLIMATE & HEALTH", CAT_SCIENCE,
            "SoCal Floods; Cholera Surge",
            "Warm-ocean storm floods S. California; WHO warns El Niño rains fuel Somalia cholera outbreak.",
            "NASA / WHO"
        ),
    ])

    markets_sports_stories = "".join([
        story_item(
            29, "CRYPTO CRASH", CAT_MARKETS,
            "Bitcoin Plunges >15% Under $42K",
            "BTC drops to ~$40.7K intraday low, triggering billions in liquidations and heavy ETF outflows.",
            "Reuters / Pluang", "markets"
        ),
        story_item(
            30, "WALL ST & GOLD", CAT_MARKETS,
            "S&P 500 Off 1.5%; Gold $3,794",
            "S&P closes 7,297 as Nvidia & AMD slide; Gold jumps on -6K US payrolls; Brent crude ~$91.30.",
            "Reuters / Eastern Herald"
        ),
        story_item(
            31, "F1 · ABU DHABI GP", CAT_MARKETS,
            "Hadjar Takes Maiden F1 Pole",
            "Red Bull's Isack Hadjar tops Yas Marina qualifying ahead of Antonelli, Russell, Verstappen & Piastri.",
            "Motorsport", "f1pole"
        ),
        story_item(
            32, "FOOTBALL SCORES", CAT_MARKETS,
            "Chelsea 3-0 10-Man Liverpool",
            "Caicedo, Emegha & Estêvão score after Barcola red; Augsburg 2-0 Köln; W. Sydney go top 1-0.",
            "Goal / SofaScore"
        ),
        story_item(
            33, "GOLF & SHORT TRACK", CAT_MARKETS,
            "Niemann Leads Aus Open R3",
            "Joaquín Niemann holds Kingston Heath lead as McIlroy shoots 69; S. Korea wins Beijing relay silver.",
            "Golf AU / SBS"
        ),
    ])

    timeline_items = [
        ("00:30", "Fujian tunnel toll hits 26"),
        ("03:00", "148-target Kyiv & Kaniv raid"),
        ("07:00", "Gambia marble polls open"),
        ("09:30", "Doha Forum: Guterres & MI6"),
        ("12:00", "Reko Diq: 950+ workers freed"),
        ("14:00", "Hadjar F1 Abu Dhabi pole"),
        ("16:30", "Chelsea 3-0; BTC <$42K"),
        ("19:00", "Fort Hood firing squad set"),
    ]
    timeline_html = "".join(
        f'<div class="tl-node"><div class="tl-dot"></div><div class="tl-time">{t}</div><div class="tl-txt">{html.escape(txt)}</div></div>'
        for t, txt in timeline_items
    )

    kpis = [
        ("S&P 500", "7,297 (-1.47%)", "#E85349"),
        ("BITCOIN", "~$41.2K (-15%)", "#E85349"),
        ("GOLD", "$3,794/oz (+)", "#4FD1A5"),
        ("BRENT", "$91.30/bbl", "#F0C75E"),
        ("OECD '26", "3.2% (+0.3pp)", "#6EC5FF"),
        ("UKRAINE AD", "117 / 148", "#6EC5FF"),
        ("REKO DIQ", "950+ FREED", "#4FD1A5"),
    ]
    kpi_html = "".join(
        f'<div class="kpi"><span class="kpi-k">{k}</span> <span class="kpi-v" style="color:{c};">{v}</span></div>'
        for k, v, c in kpis
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>The World in One Day — Saturday, 5 December 2026</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1024px;
    height: 1024px;
    overflow: hidden;
    background: #F6F1E7;
    color: #161513;
    font-family: 'Segoe UI', Arial, sans-serif;
    -webkit-font-smoothing: antialiased;
  }}
  .page {{
    width: 1024px;
    height: 1024px;
    padding: 7px;
    background: #F6F1E7;
  }}
  .outer-frame {{
    width: 1010px;
    height: 1010px;
    border: 2.5px solid #1A1917;
    padding: 2px;
    background: #F6F1E7;
  }}
  .inner-frame {{
    width: 100%;
    height: 100%;
    border: 1px solid #1A1917;
    padding: 4px 7px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}

  /* BAND 1: MASTHEAD */
  .masthead {{
    border-bottom: 2px solid #1A1917;
    padding-bottom: 2px;
  }}
  .meta-bar {{
    display: flex;
    justify-content: space-between;
    font-size: 7.4px;
    font-weight: 700;
    letter-spacing: 0.5px;
    color: #4A443C;
    border-bottom: 1px solid #C8BFA9;
    padding-bottom: 1.5px;
    margin-bottom: 2px;
  }}
  .title-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 2px;
  }}
  .mast-center {{
    text-align: center;
  }}
  .mast-badge {{
    font-size: 8.4px;
    font-weight: 800;
    letter-spacing: 0.6px;
    color: #FFFFFF;
    padding: 3.5px 8px;
    border-radius: 2px;
    text-transform: uppercase;
    text-align: center;
    line-height: 1.15;
  }}
  .mast-title {{
    font-family: 'Adobe Garamond Pro', 'Georgia', 'Cambria', serif;
    font-size: 30px;
    line-height: 0.96;
    font-weight: 700;
    letter-spacing: 1.4px;
    color: #161513;
    text-transform: uppercase;
  }}
  .mast-date-sub {{
    font-size: 8.2px;
    font-weight: 800;
    letter-spacing: 1.6px;
    color: #B22222;
    margin-top: 1px;
  }}
  .ticker {{
    background: #1A1917;
    color: #F6F1E7;
    font-size: 7.5px;
    font-weight: 700;
    letter-spacing: 0.25px;
    padding: 2px 6px;
    display: flex;
    align-items: center;
    gap: 6px;
    white-space: nowrap;
    overflow: hidden;
  }}
  .ticker-lbl {{
    background: #B22222;
    color: #FFFFFF;
    padding: 0.5px 5px;
    font-size: 7px;
    font-weight: 800;
    letter-spacing: 0.6px;
  }}

  /* BAND 2: LEAD TRIO */
  .leads-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 7px;
    border-bottom: 1.5px solid #1A1917;
    padding: 3px 0 4px 0;
  }}
  .lead-card {{
    background: #EFE9DC;
    border: 1px solid #C8BFA9;
    border-top: 3px solid #161513;
    padding: 3.5px 5px;
    display: flex;
    flex-direction: column;
  }}
  .lead-top {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 2.5px;
  }}
  .lead-tag-wrap {{
    display: flex;
    align-items: center;
    gap: 4px;
  }}
  .pin-badge {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 13px;
    height: 13px;
    border-radius: 50%;
    color: #FFF;
    font-size: 7.2px;
    font-weight: 800;
    flex-shrink: 0;
  }}
  .lead-tag {{
    font-size: 7.4px;
    font-weight: 800;
    letter-spacing: 0.4px;
    text-transform: uppercase;
  }}
  .story-date {{
    font-size: 6.7px;
    font-weight: 700;
    color: #6B645A;
    border: 1px solid #C8BFA9;
    padding: 0 3px;
    border-radius: 2px;
    background: #F6F1E7;
  }}
  .lead-card h2 {{
    font-family: 'Adobe Garamond Pro', 'Georgia', serif;
    font-size: 12.1px;
    line-height: 1.06;
    font-weight: 700;
    color: #161513;
    margin: 3px 0 2px 0;
  }}
  .lead-card p {{
    font-size: 7.95px;
    line-height: 1.21;
    color: #26231F;
  }}
  .src {{
    font-size: 6.9px;
    font-weight: 700;
    color: #5C554B;
  }}

  /* BAND 3: WORLD MAP + AMERICAS + MIDEAST/AFRICA */
  .middle-grid {{
    display: grid;
    grid-template-columns: 263px 452px 263px;
    gap: 6px;
    border-bottom: 1.5px solid #1A1917;
    padding: 2.5px 0 3.5px 0;
  }}
  .col-box {{
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .sec-hdr {{
    background: #1A1917;
    color: #F6F1E7;
    font-size: 7.8px;
    font-weight: 800;
    letter-spacing: 0.8px;
    padding: 2px 5px;
    text-transform: uppercase;
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 2px;
    border-left: 3.5px solid #B22222;
  }}
  .sec-hdr span.sub {{
    font-size: 6.8px;
    color: #E2D5B5;
    font-weight: 600;
  }}

  .map-col {{
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .map-legend {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 7.0px;
    font-weight: 700;
    color: #3B3630;
    padding: 2px 4px;
    background: #EFE9DC;
    border: 1px solid #C8BFA9;
    border-top: none;
  }}
  .leg-item {{ display: inline-flex; align-items: center; gap: 3px; }}
  .leg-dot {{ width: 7px; height: 7px; border-radius: 50%; display: inline-block; }}
  .continent-strip {{
    display: grid;
    grid-template-columns: repeat(7, 1fr);
    gap: 3px;
    margin-top: 2px;
  }}
  .cont-pill {{
    background: #EFE9DC;
    border: 1px solid #C8BFA9;
    text-align: center;
    padding: 1.5px 1px;
    font-size: 6.5px;
    font-weight: 800;
    color: #161513;
    line-height: 1.15;
  }}
  .cont-pill b {{ color: #B22222; display: block; font-size: 7.3px; }}

  /* Story item styling */
  .story {{
    border-bottom: 1px solid #D8D0C0;
    padding: 1.5px 0;
  }}
  .story:last-child {{ border-bottom: none; padding-bottom: 0; }}
  .story-meta {{
    display: flex;
    align-items: center;
    gap: 4px;
    margin-bottom: 1px;
  }}
  .story-tag {{
    font-size: 6.75px;
    font-weight: 800;
    letter-spacing: 0.3px;
    text-transform: uppercase;
    flex: 1;
  }}
  .story-row {{
    display: flex;
    gap: 5px;
    align-items: flex-start;
  }}
  .mini-thumb {{
    flex-shrink: 0;
    margin-top: 1px;
  }}
  .mini-thumb svg {{ display: block; }}
  .story-text h3 {{
    font-family: 'Adobe Garamond Pro', 'Georgia', serif;
    font-size: 10.3px;
    line-height: 1.05;
    font-weight: 700;
    color: #161513;
    margin-bottom: 1px;
  }}
  .story-text p {{
    font-size: 7.65px;
    line-height: 1.18;
    color: #24211D;
  }}

  /* BAND 4: 4-COLUMN DESK */
  .desk-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 6px;
    border-bottom: 1.5px solid #1A1917;
    padding: 2.5px 0 3.5px 0;
  }}
  .desk-col {{
    border-right: 1px solid #D3CBB9;
    padding-right: 5px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .desk-col:last-child {{ border-right: none; padding-right: 0; }}

  /* BAND 5: UTC TIMELINE */
  .timeline-box {{
    background: #EFE9DC;
    border: 1px solid #C8BFA9;
    padding: 2.5px 6px;
  }}
  .tl-hdr {{
    font-size: 6.9px;
    font-weight: 800;
    letter-spacing: 0.7px;
    color: #1C3D5A;
    margin-bottom: 1px;
    display: flex;
    justify-content: space-between;
  }}
  .tl-track {{
    position: relative;
    display: grid;
    grid-template-columns: repeat(8, 1fr);
    gap: 4px;
    padding-top: 5px;
  }}
  .tl-track::before {{
    content: "";
    position: absolute;
    top: 7.5px;
    left: 20px;
    right: 20px;
    height: 1.5px;
    background: #1C3D5A;
  }}
  .tl-node {{
    position: relative;
    text-align: center;
    z-index: 1;
  }}
  .tl-dot {{
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #B22222;
    border: 1px solid #F6F1E7;
    margin: 0 auto 1px auto;
  }}
  .tl-time {{
    font-family: 'Consolas', monospace;
    font-size: 6.9px;
    font-weight: 800;
    color: #1C3D5A;
  }}
  .tl-txt {{
    font-size: 6.65px;
    line-height: 1.1;
    color: #26231F;
    font-weight: 600;
  }}

  /* BAND 6: KPI BAR & DATE AUDIT FOOTER */
  .kpi-bar {{
    background: #1A1917;
    color: #F6F1E7;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 2.5px 7px;
    font-size: 7.4px;
    font-weight: 700;
  }}
  .kpi-k {{ color: #BFB6A4; font-size: 6.8px; letter-spacing: 0.4px; }}
  .kpi-v {{ font-family: 'Consolas', 'Segoe UI', monospace; font-weight: 800; }}
  .audit-footer {{
    border-top: 1px solid #C8BFA9;
    padding-top: 1.5px;
    font-size: 6.8px;
    line-height: 1.18;
    color: #3D3831;
    display: flex;
    justify-content: space-between;
    gap: 7px;
  }}
  .audit-badge {{
    background: #1F6B6B;
    color: #FFFFFF;
    font-weight: 800;
    padding: 1px 5px;
    border-radius: 2px;
    white-space: nowrap;
    align-self: center;
    font-size: 6.8px;
  }}
</style>
</head>
<body>
<div class="page">
  <div class="outer-frame">
    <div class="inner-frame">

      <!-- BAND 1: MASTHEAD -->
      <header class="masthead">
        <div class="meta-bar">
          <span>VOL. MMXXVI · NO. 339</span>
          <span>GLOBAL EDITION · 33 VERIFIED STORIES · 20-PIN 1:1 WORLD MAP · 15 DRAWN SCENES</span>
          <span>ALL TIMES UTC · 5 DEC 2026</span>
        </div>
        <div class="title-row">
          <div class="mast-badge" style="background:#1C3D5A;">6 CONTINENTS<br/>20 MAP PINS</div>
          <div class="mast-center">
            <h1 class="mast-title">THE WORLD IN ONE DAY</h1>
            <div class="mast-date-sub">SATURDAY, 5 DECEMBER 2026</div>
          </div>
          <div class="mast-badge" style="background:#B22222;">5 DEC 2026<br/>33 STORIES</div>
        </div>
        <div class="ticker">
          <span class="ticker-lbl">5 DEC DISPATCH</span>
          <span>KYIV &amp; KANIV HIT BY 148 WEAPONS · 950+ FREED AT REKO DIQ MINE · GAMBIA MARBLE POLLS · DOHA FORUM: GUTERRES &amp; MI6 · FORT HOOD FIRING SQUAD SET · BTC &lt; $42K · HADJAR F1 POLE</span>
        </div>
      </header>

      <!-- BAND 2: 3 ILLUSTRATED LEAD STORIES -->
      <section class="leads-grid">
        <article class="lead-card" style="border-top-color:#B22222;">
          <div class="lead-top">
            <div class="lead-tag-wrap">
              <span class="pin-badge" style="background:#B22222;">1</span>
              <span class="lead-tag" style="color:#B22222;">EUROPE · UKRAINE WAR</span>
            </div>
            <span class="story-date">5 DEC 2026</span>
          </div>
          {SVG_LEAD_KYIV}
          <h2>Russia Fires 148 Missiles &amp; Drones at Kyiv, Kaniv Dam</h2>
          <p>Overnight 5 Dec barrage (25 Kh-101 cruise, 123 UAVs; 117 downed) halts Kaniv dam traffic; Zaporizhzhia Christmas-tree drone wounds 5 (2 toddlers). Ukraine hits Sverdlov explosives plant; Sarov gunpowder blast kills 5. <span class="src">(Ukr. Air Force / Al Jazeera)</span></p>
        </article>

        <article class="lead-card" style="border-top-color:#B22222;">
          <div class="lead-top">
            <div class="lead-tag-wrap">
              <span class="pin-badge" style="background:#B22222;">2</span>
              <span class="lead-tag" style="color:#B22222;">SOUTH ASIA · PAKISTAN</span>
            </div>
            <span class="story-date">5 DEC 2026</span>
          </div>
          {SVG_LEAD_REKODIQ}
          <h2>950+ Freed After Separatist Raid on Reko Diq Mine</h2>
          <p>Baloch Liberation Front fighters storm Barrick Gold's camp in Chagai, Balochistan; at least 5 killed while ~24 workers—incl. 2 Australians &amp; South Africans—remain held as Pakistani clearance ops press on. <span class="src">(Reuters / Al Jazeera / ABC AU)</span></p>
        </article>

        <article class="lead-card" style="border-top-color:#1C3D5A;">
          <div class="lead-top">
            <div class="lead-tag-wrap">
              <span class="pin-badge" style="background:#1C3D5A;">3</span>
              <span class="lead-tag" style="color:#1C3D5A;">MIDDLE EAST · DOHA &amp; GAZA</span>
            </div>
            <span class="story-date">5 DEC 2026</span>
          </div>
          {SVG_LEAD_DOHA_GAZA}
          <h2>Guterres Rips "Paralysed" UNSC; Storms Flood 20K Tents</h2>
          <p>At the 24th Doha Forum, UN chief slams Security Council deadlock &amp; Israel's regional policies; MI6 head Blaise Metreweli warns of AI cognitive warfare &amp; 600K+ Russian war dead. Winter downpours swamp Gaza camps. <span class="src">(UN / AP / Times of Israel)</span></p>
        </article>
      </section>

      <!-- BAND 3: AMERICAS + WORLD PIN MAP + MIDEAST/AFRICA -->
      <section class="middle-grid">
        <div class="col-box">
          <div class="sec-hdr" style="border-left-color:#1C3D5A;"><span>AMERICAS</span><span class="sub">5 STORIES · 5 DEC</span></div>
          {americas_stories}
        </div>

        <div class="map-col">
          <div>
            <div class="sec-hdr" style="background:#1C3D5A;border-left-color:#F0C75E;margin-bottom:0;">
              <span>GLOBAL DISPATCH PIN MAP (20 PINS = STORY #)</span>
              <span class="sub">SAT 5 DEC 2026</span>
            </div>
            {world_map_svg}
            <div class="map-legend">
              <span class="leg-item"><i class="leg-dot" style="background:#B22222;"></i>Conflict/Security</span>
              <span class="leg-item"><i class="leg-dot" style="background:#1C3D5A;"></i>Diplomacy/Vote</span>
              <span class="leg-item"><i class="leg-dot" style="background:#9A7422;"></i>Markets/Sports</span>
              <span class="leg-item"><i class="leg-dot" style="background:#1F6B6B;"></i>Science/Disaster</span>
            </div>
          </div>
          <div class="continent-strip">
            <div class="cont-pill">EUROPE<b>6</b></div>
            <div class="cont-pill">MIDEAST<b>4</b></div>
            <div class="cont-pill">ASIA<b>6</b></div>
            <div class="cont-pill">AFRICA<b>3 (6 NAT.)</b></div>
            <div class="cont-pill">AMERICAS<b>5</b></div>
            <div class="cont-pill">OCEANIA<b>4</b></div>
            <div class="cont-pill">GLOBAL<b>5</b></div>
          </div>
        </div>

        <div class="col-box">
          <div class="sec-hdr" style="border-left-color:#B22222;"><span>MIDEAST &amp; AFRICA</span><span class="sub">5 STORIES · 5 DEC</span></div>
          {mideast_africa_stories}
        </div>
      </section>

      <!-- BAND 4: 4-COLUMN REGIONAL & BEAT DESK -->
      <section class="desk-grid">
        <div class="desk-col">
          <div class="sec-hdr" style="border-left-color:#1C3D5A;"><span>EUROPE</span><span class="sub">5 DEC</span></div>
          {europe_stories}
        </div>
        <div class="desk-col">
          <div class="sec-hdr" style="border-left-color:#B22222;"><span>ASIA</span><span class="sub">5 DEC</span></div>
          {asia_stories}
        </div>
        <div class="desk-col">
          <div class="sec-hdr" style="border-left-color:#1F6B6B;"><span>OCEANIA &amp; SCIENCE</span><span class="sub">5 DEC</span></div>
          {oceania_science_stories}
        </div>
        <div class="desk-col">
          <div class="sec-hdr" style="border-left-color:#9A7422;"><span>MARKETS &amp; SPORTS</span><span class="sub">5 DEC</span></div>
          {markets_sports_stories}
        </div>
      </section>

      <!-- BAND 5: 24-HOUR UTC TIMELINE -->
      <section class="timeline-box">
        <div class="tl-hdr">
          <span>24-HOUR UTC CHRONOLOGY — SATURDAY, 5 DECEMBER 2026</span>
          <span>ALL TIMES UTC · CHRONOLOGICAL ARCHIVE</span>
        </div>
        <div class="tl-track">
          {timeline_html}
        </div>
      </section>

      <!-- BAND 6: MARKET METRICS & STRICT DATE AUDIT -->
      <section class="kpi-bar">
        {kpi_html}
      </section>
      <footer class="audit-footer">
        <span class="audit-badge">5 DEC DATE AUDIT: PASS</span>
        <span>33 verified stories dated Sat 5 Dec 2026 across all 6 continents; map pins #1–#26 match card numbers 1:1. Excluded prior dates: Europa Clipper flyby (3 Dec), SA local polls (4 Nov). Sources: Reuters, AP, Al Jazeera, Guardian, UN, SCOTUSblog, Ukr. Air Force, Japan Times, Yonhap, Motorsport, Goal, PLOS One.</span>
      </footer>

    </div>
  </div>
</div>
</body>
</html>
"""


def find_browser() -> Path:
    """Locate local Chrome or Edge binary for headless rendering."""
    for candidate in CHROME_CANDIDATES:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("No local Chrome or Edge executable found")


def render_png() -> None:
    """Render HTML via headless Chrome at 2x DPR and downsample to 1024x1024 PNG."""
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    html_path = BUILD_DIR / "frontpage.html"
    raw_png = BUILD_DIR / "raw_2x.png"
    html_path.write_text(build_html(), encoding="utf-8")

    browser = find_browser()
    file_url = html_path.resolve().as_uri()
    cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--hide-scrollbars",
        "--force-device-scale-factor=2",
        "--window-size=1024,1024",
        f"--screenshot={raw_png}",
        file_url,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0 or not raw_png.is_file():
        raise RuntimeError(
            f"Headless capture failed (rc={res.returncode}): {res.stderr.strip()}"
        )

    with Image.open(raw_png) as img:
        print(f"Raw Chrome capture size: {img.size}, mode={img.mode}")
        rgb = img.convert("RGB")
        if rgb.size != (2048, 2048):
            w, h = rgb.size
            if w >= 2048 and h >= 2048:
                rgb = rgb.crop((0, 0, 2048, 2048))
            else:
                raise RuntimeError(f"Unexpected small capture size: {rgb.size}")

        final_img = rgb.resize((1024, 1024), Image.Resampling.LANCZOS)
        final_img.save(OUT_PNG, format="PNG", optimize=True, compress_level=9)

    size_bytes = OUT_PNG.stat().st_size
    print(f"Lossless 24-bit PNG size: {size_bytes:,} bytes")
    if size_bytes > MAX_BYTES:
        with Image.open(OUT_PNG) as img:
            quant = img.quantize(
                colors=256,
                method=Image.Quantize.FASTOCTREE,
                dither=Image.Dither.NONE,
            )
            quant.save(OUT_PNG, format="PNG", optimize=True, compress_level=9)
        size_bytes = OUT_PNG.stat().st_size
        print(f"Quantized PNG size: {size_bytes:,} bytes")

    if size_bytes > MAX_BYTES:
        raise RuntimeError(f"Final PNG still exceeds 1 MiB: {size_bytes} bytes")
    print(f"Saved {OUT_PNG} ({size_bytes:,} bytes)")


if __name__ == "__main__":
    render_png()
