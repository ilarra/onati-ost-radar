#!/usr/bin/env python3
"""
Fetch and aggregate OST / VOSE (Original Version with Subtitles) film screenings
within 80 km of Oñati (Gipuzkoa, Basque Country) over the next 30 days.

Data sources (all public, live):
  1. whatson.movie         — Greater Bilbao & Donostia/Gipuzkoa VOSE showtimes + metadata
  2. SADE Cines            — Donostia (Antiguo Berri, Príncipe, Trueba) official V.O.S. + ticket links
  3. Cines Golem           — Pamplona (Yamaguchi, Baiona, La Morea) & Bilbao (Alhóndiga) V.O.S.E.
  4. Euskadiko Filmategia  — Vitoria-Gasteiz, Donostia, Bilbao, Pamplona (30-day+ programme)
  5. Filmoteca de Navarra  — Pamplona official VOSE programme
  6. Kulturklik Open Data  — Euskadi municipal cineclubs & cultural centres (Bergara, Vitoria,
                             Ermua, Tabakalera, Bilbao Cineclub Fas, Getxo, Hondarribia, etc.)
"""

from __future__ import annotations

import concurrent.futures
import datetime as dt
import html as html_lib
import json
import math
import os
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

# Oñati centre coordinates
ONATI_LAT = 43.0333
ONATI_LON = -2.4167
RADIUS_KM = 80.0
WINDOW_DAYS = 30

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    return round(2 * r * math.asin(math.sqrt(a)), 1)


def fetch_text(url: str, encoding: str = "utf-8", timeout: int = 12) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode(encoding, errors="replace")


def clean_html(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = html_lib.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


# Venue registry: slug -> metadata (coordinates, city, drive_min, category, url)
VENUES: dict[str, dict[str, Any]] = {
    # Hyper-local (≤ 25 km)
    "seminarixoa_bergara": {
        "name": "Seminarixoa (Cineclub Bergara)",
        "city": "Bergara",
        "region": "Gipuzkoa",
        "lat": 43.1177,
        "lon": -2.4133,
        "drive_min": 14,
        "category": "cineclub",
        "url": "https://www.seminarixoa.eus/",
    },
    "ermua_antzokia": {
        "name": "Ermua Antzokia",
        "city": "Ermua",
        "region": "Bizkaia",
        "lat": 43.1869,
        "lon": -2.5026,
        "drive_min": 28,
        "category": "cineclub",
        "url": "https://www.ermua.es/",
    },
    "zugaza_durango": {
        "name": "Cine Zugaza (CineClub Durango)",
        "city": "Durango",
        "region": "Bizkaia",
        "lat": 43.1712,
        "lon": -2.6319,
        "drive_min": 31,
        "category": "cineclub",
        "url": "https://www.zugazazinema.com/",
    },
    # Vitoria-Gasteiz (~29 km)
    "artium_vitoria": {
        "name": "Artium Museoa (Filmoteka)",
        "city": "Vitoria-Gasteiz",
        "region": "Álava",
        "lat": 42.8467,
        "lon": -2.6666,
        "drive_min": 42,
        "category": "filmoteca",
        "url": "https://www.filmoteka.eus/es/programacion",
    },
    "el_cinecito_vitoria": {
        "name": "El Cinecito",
        "city": "Vitoria-Gasteiz",
        "region": "Álava",
        "lat": 42.8469,
        "lon": -2.6725,
        "drive_min": 42,
        "category": "cineclub",
        "url": "https://www.vitoria-gasteiz.org/",
    },
    "florida_vitoria": {
        "name": "Cines Florida",
        "city": "Vitoria-Gasteiz",
        "region": "Álava",
        "lat": 42.8439,
        "lon": -2.6716,
        "drive_min": 42,
        "category": "arthouse",
        "url": "https://www.cinesflorida.com/",
    },
    # Donostia / San Sebastián (~47 km)
    "antiguo_berri_donostia": {
        "name": "Cines Antiguo Berri (SADE)",
        "city": "Donostia",
        "region": "Gipuzkoa",
        "lat": 43.3147,
        "lon": -2.0029,
        "drive_min": 54,
        "category": "arthouse",
        "url": "https://sadecines.com/fls/cartelera/vos",
    },
    "principe_donostia": {
        "name": "Cines Príncipe (SADE)",
        "city": "Donostia",
        "region": "Gipuzkoa",
        "lat": 43.3237,
        "lon": -1.9844,
        "drive_min": 56,
        "category": "arthouse",
        "url": "https://sadecines.com/fls/cartelera/vos",
    },
    "trueba_donostia": {
        "name": "Trueba Zinemak (SADE)",
        "city": "Donostia",
        "region": "Gipuzkoa",
        "lat": 43.3249,
        "lon": -1.9746,
        "drive_min": 56,
        "category": "arthouse",
        "url": "https://sadecines.com/fls/cartelera/vos",
    },
    "tabakalera_donostia": {
        "name": "Tabakalera",
        "city": "Donostia",
        "region": "Gipuzkoa",
        "lat": 43.3161,
        "lon": -1.9756,
        "drive_min": 55,
        "category": "filmoteca",
        "url": "https://www.tabakalera.eus/es/cine",
    },
    "egia_donostia": {
        "name": "Centro Cultural Egia",
        "city": "Donostia",
        "region": "Gipuzkoa",
        "lat": 43.3175,
        "lon": -1.9708,
        "drive_min": 56,
        "category": "cineclub",
        "url": "https://www.donostiakultura.eus/",
    },
    "okendo_donostia": {
        "name": "Centro Cultural Okendo",
        "city": "Donostia",
        "region": "Gipuzkoa",
        "lat": 43.3263,
        "lon": -1.9704,
        "drive_min": 56,
        "category": "cineclub",
        "url": "https://www.donostiakultura.eus/",
    },
    "donostia_kultura": {
        "name": "Donostia Kultura",
        "city": "Donostia",
        "region": "Gipuzkoa",
        "lat": 43.3210,
        "lon": -1.9812,
        "drive_min": 56,
        "category": "cineclub",
        "url": "https://www.donostiakultura.eus/",
    },
    "cinesa_urbil": {
        "name": "Cinesa Urbil",
        "city": "Usurbil",
        "region": "Gipuzkoa",
        "lat": 43.2683,
        "lon": -2.0185,
        "drive_min": 48,
        "category": "multiplex",
        "url": "https://www.cinesa.es/cines/urbil/",
    },
    "cinesa_garbera": {
        "name": "Cinesa Luxe Garbera",
        "city": "Donostia",
        "region": "Gipuzkoa",
        "lat": 43.3119,
        "lon": -1.9462,
        "drive_min": 56,
        "category": "multiplex",
        "url": "https://www.cinesa.es/cines/garbera/",
    },
    "niessen_errenteria": {
        "name": "Niessen Zinemak",
        "city": "Errenteria",
        "region": "Gipuzkoa",
        "lat": 43.3125,
        "lon": -1.8992,
        "drive_min": 58,
        "category": "arthouse",
        "url": "https://www.niessenzinemak.com/",
    },
    "ocine_mendibil": {
        "name": "Ocine Mendibil",
        "city": "Irun",
        "region": "Gipuzkoa",
        "lat": 43.3382,
        "lon": -1.7897,
        "drive_min": 65,
        "category": "multiplex",
        "url": "https://www.ocinemendibil.es/",
    },
    "hondarribia_kultura": {
        "name": "Itsas Etxea Auditoriuma",
        "city": "Hondarribia",
        "region": "Gipuzkoa",
        "lat": 43.3625,
        "lon": -1.7915,
        "drive_min": 68,
        "category": "cineclub",
        "url": "https://www.hondarribia.eus/",
    },
    # Greater Bilbao (~49–57 km)
    "golem_alhondiga": {
        "name": "Golem Alhóndiga (Azkuna Zentroa)",
        "city": "Bilbao",
        "region": "Bizkaia",
        "lat": 43.2597,
        "lon": -2.9369,
        "drive_min": 54,
        "category": "arthouse",
        "url": "https://www.golem.es/golem/golem-alhondiga",
    },
    "cinesa_zubiarte": {
        "name": "Cinesa Zubiarte",
        "city": "Bilbao",
        "region": "Bizkaia",
        "lat": 43.2673,
        "lon": -2.9412,
        "drive_min": 55,
        "category": "multiplex",
        "url": "https://www.cinesa.es/cines/zubiarte/",
    },
    "cineclub_fas_bilbao": {
        "name": "Salón Indautxu (Cineclub Fas)",
        "city": "Bilbao",
        "region": "Bizkaia",
        "lat": 43.2602,
        "lon": -2.9419,
        "drive_min": 55,
        "category": "cineclub",
        "url": "https://www.cineclubfas.com/",
    },
    "bellas_artes_bilbao": {
        "name": "Museo de Bellas Artes (Filmoteka)",
        "city": "Bilbao",
        "region": "Bizkaia",
        "lat": 43.2657,
        "lon": -2.9378,
        "drive_min": 55,
        "category": "filmoteca",
        "url": "https://www.filmoteka.eus/es/programacion",
    },
    "cinesa_max_ocio": {
        "name": "Cinesa Max Ocio",
        "city": "Barakaldo",
        "region": "Bizkaia",
        "lat": 43.2899,
        "lon": -2.9999,
        "drive_min": 58,
        "category": "multiplex",
        "url": "https://www.cinesa.es/cines/max-ocio/",
    },
    "yelmo_megapark": {
        "name": "Cine Yelmo Megapark",
        "city": "Barakaldo",
        "region": "Bizkaia",
        "lat": 43.2909,
        "lon": -3.0056,
        "drive_min": 58,
        "category": "multiplex",
        "url": "https://www.yelmocines.es/",
    },
    "yelmo_artea": {
        "name": "Cine Yelmo Artea",
        "city": "Leioa",
        "region": "Bizkaia",
        "lat": 43.3372,
        "lon": -2.9905,
        "drive_min": 64,
        "category": "multiplex",
        "url": "https://www.yelmocines.es/",
    },
    "muxikebarri_getxo": {
        "name": "Muxikebarri (Zinemabarri)",
        "city": "Getxo",
        "region": "Bizkaia",
        "lat": 43.3484,
        "lon": -3.0091,
        "drive_min": 66,
        "category": "cineclub",
        "url": "https://www.getxo.eus/",
    },
    "serantes_santurtzi": {
        "name": "Serantes Kultur Aretoa (Cine Club)",
        "city": "Santurtzi",
        "region": "Bizkaia",
        "lat": 43.3292,
        "lon": -3.0320,
        "drive_min": 64,
        "category": "cineclub",
        "url": "https://www.serantes.com/",
    },
    # Pamplona / Iruña (~67 km)
    "golem_baiona": {
        "name": "Golem Baiona",
        "city": "Pamplona / Iruña",
        "region": "Navarra",
        "lat": 42.8136,
        "lon": -1.6579,
        "drive_min": 72,
        "category": "arthouse",
        "url": "https://www.golem.es/golem/golem-baiona",
    },
    "golem_yamaguchi": {
        "name": "Golem Yamaguchi",
        "city": "Pamplona / Iruña",
        "region": "Navarra",
        "lat": 42.8110,
        "lon": -1.6626,
        "drive_min": 72,
        "category": "arthouse",
        "url": "https://www.golem.es/golem/golem-yamaguchi",
    },
    "golem_la_morea": {
        "name": "Golem La Morea",
        "city": "Cordovilla (Pamplona)",
        "region": "Navarra",
        "lat": 42.7905,
        "lon": -1.6352,
        "drive_min": 74,
        "category": "multiplex",
        "url": "https://www.golem.es/golem/golem-la-morea",
    },
    "filmoteca_navarra": {
        "name": "Filmoteca de Navarra",
        "city": "Pamplona / Iruña",
        "region": "Navarra",
        "lat": 42.8054,
        "lon": -1.6601,
        "drive_min": 73,
        "category": "filmoteca",
        "url": "https://www.filmotecanavarra.com/es/programacion.asp",
    },
}

# Pre-compute distances from Oñati
for v in VENUES.values():
    v["distance_km"] = haversine_km(ONATI_LAT, ONATI_LON, v["lat"], v["lon"])

LANG_NAMES = {
    "en": "English",
    "fr": "French",
    "de": "German",
    "it": "Italian",
    "pl": "Polish",
    "ja": "Japanese",
    "ko": "Korean",
    "zh": "Mandarin",
    "es": "Spanish",
    "eu": "Basque",
    "ar": "Arabic",
    "no": "Norwegian",
    "pt": "Portuguese",
    "other": "Original / Multi",
}


def canonical_film_key(title: str) -> str:
    """Normalize Spanish/English titles so identical films merge across sources."""
    t = title.lower().strip()
    # Strip VOSE/VOS tags and quotes
    t = re.sub(r"\(v\.?o\.?s\.?e?\.?\)", "", t)
    t = re.sub(r"[\"'«»“”]", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    # Known cross-language title aliases in this window
    aliases = {
        "dune: parte tres": "dune: part three",
        "vengadores: doomsday": "avengers: doomsday",
        "cartas de estado": "yellow letters",
        "cartas de estado (yellow letters)": "yellow letters",
        "el apartamento": "the apartment",
        "interestellar": "interstellar",
        "interstellar": "interstellar",
        "puedes verlo todo": "you can see everything",
        "comer, beber, amar": "eat drink man woman",
        "recuerdos desde fukushima": "fukushima, mon amour",
        "el espejismo": "the mirage",
    }
    if t in aliases:
        t = aliases[t]
    # Remove accents for key matching
    for a, b in [
        ("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"),
        ("ñ", "n"), ("ü", "u"),
    ]:
        t = t.replace(a, b)
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t


def parse_whatson(city_slug: str, start_date: str, end_date: str) -> list[dict[str, Any]]:
    url = f"https://whatson.movie/listings/{city_slug}/"
    page = fetch_text(url)
    starts = [m.start() for m in re.finditer(r'<div class="grid-card"', page)]
    results: list[dict[str, Any]] = []

    for i, st in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else len(page)
        chunk = page[st:end]
        tag_end = chunk.find(">")
        if tag_end == -1:
            continue
        attrs = dict(re.findall(r'(data-[a-z0-9_-]+)="([^"]*)"', chunk[:tag_end]))
        vose_sess_str = attrs.get("data-vose-sessions", "").strip()
        if attrs.get("data-vose") != "true" and not vose_sess_str:
            continue
        inner = chunk[tag_end + 1 : tag_end + 4000]

        # Extract bilingual title
        title_m = re.search(
            r'<a[^>]*class="grid-title"[^>]*data-es="([^"]*)"[^>]*data-en="([^"]*)"',
            inner,
        )
        if title_m:
            title_es = html_lib.unescape(title_m.group(1)).strip()
            title_en = html_lib.unescape(title_m.group(2)).strip()
        else:
            t2 = re.search(r'<a[^>]*class="grid-title"[^>]*>(.*?)</a>', inner, re.S)
            title_es = title_en = clean_html(t2.group(1)) if t2 else "Unknown"

        poster_m = re.search(r'<div class="grid-poster"><img[^>]+src="([^"]+)"', inner)
        poster = poster_m.group(1) if poster_m else ""

        meta_m = re.search(
            r'<div class="grid-meta"><span[^>]*data-en="([^"]*)"', inner
        )
        meta_en = html_lib.unescape(meta_m.group(1)).strip() if meta_m else ""
        runtime_m = re.search(r"(\d+)\s*min", meta_en)
        runtime = int(runtime_m.group(1)) if runtime_m else None

        # Extract genres from meta_en like "US · 2026 · Science Fiction, Adventure · 151 min"
        meta_parts = [p.strip() for p in meta_en.split("·")]
        genre = meta_parts[2] if len(meta_parts) >= 4 else ""

        syn_m = re.search(
            r'<div class="grid-synopsis"[^>]*data-en="([^"]*)"', inner
        )
        synopsis = html_lib.unescape(syn_m.group(1)).strip() if syn_m else ""
        if not synopsis:
            syn_es = re.search(
                r'<div class="grid-synopsis"[^>]*>(.*?)</div>', inner, re.S
            )
            synopsis = clean_html(syn_es.group(1)) if syn_es else ""

        lang = (attrs.get("data-lang") or "other").lower()
        score_raw = attrs.get("data-score", "")
        score = float(score_raw) if re.match(r"^\d+(\.\d+)?$", score_raw) else None
        year_raw = attrs.get("data-year", "")
        year = int(year_raw) if year_raw.isdigit() else None
        origin = attrs.get("data-origin", "")
        is_new = attrs.get("data-isnew") == "true"

        film_link_m = re.search(r'<a href="\.\./([^"]+)" class="grid-title"', inner)
        info_url = (
            f"https://whatson.movie/listings/{film_link_m.group(1)}"
            if film_link_m
            else url
        )

        # Parse sessions: cinema_slug:YYYY-MM-DDTHH:MM
        sessions = []
        for token in vose_sess_str.split(","):
            token = token.strip()
            if ":" not in token or "T" not in token:
                continue
            venue_slug, iso_dt = token.split(":", 1)
            date_part, time_part = iso_dt.split("T", 1)
            if not (start_date <= date_part <= end_date):
                continue
            if venue_slug not in VENUES:
                continue
            if VENUES[venue_slug]["distance_km"] > RADIUS_KM:
                continue
            sessions.append(
                {
                    "venue_id": venue_slug,
                    "date": date_part,
                    "time": time_part[:5],
                    "version": "VOSE",
                    "ticket_url": VENUES[venue_slug]["url"],
                    "source": f"whatson.movie ({city_slug})",
                }
            )

        if sessions:
            results.append(
                {
                    "key": canonical_film_key(title_en or title_es),
                    "title": title_en or title_es,
                    "title_es": title_es,
                    "year": year,
                    "origin": origin,
                    "lang": lang,
                    "runtime": runtime,
                    "genre": genre,
                    "score": score,
                    "is_new": is_new,
                    "poster": poster,
                    "synopsis": synopsis,
                    "info_url": info_url,
                    "sessions": sessions,
                }
            )
    return results


def parse_sade(start_date: str, end_date: str) -> list[dict[str, Any]]:
    url = "https://sadecines.com/fls/cartelera/vos"
    page = fetch_text(url)
    results: list[dict[str, Any]] = []

    venue_map = {
        "Antiguo Berri": "antiguo_berri_donostia",
        "Príncipe": "principe_donostia",
        "Trueba": "trueba_donostia",
    }

    # Split by movie item blocks containing JSvose
    blocks = re.split(r'(?=<div[^>]+class="[^"]*\bsd_i\b[^"]*")', page)
    year_now = int(start_date[:4])

    for b in blocks:
        if "JSvose" not in b:
            continue
        title_m = re.search(r'<p class="sd_nmTit"><a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', b, re.S)
        if not title_m:
            continue
        info_url = title_m.group(1)
        raw_title = clean_html(title_m.group(2))
        clean_title = re.sub(r"\s*\(V\.O\.S\.?\)\s*$", "", raw_title, flags=re.I).strip()

        cine_m = re.search(r'<span class="cineTXT">Cine:</span>\s*<strong>(.*?)</strong>', b, re.S)
        cine_name = clean_html(cine_m.group(1)) if cine_m else ""
        venue_id = venue_map.get(cine_name)
        if not venue_id:
            continue

        poster_m = re.search(r'class="linkImgAfiche"[^>]*><img[^>]+src="([^"]+)"', b)
        poster = poster_m.group(1) if poster_m else ""

        # Parse each day's time block: <div id="itmHrs..." class="itemHoras itH2012 ...">
        sessions = []
        for day_m in re.finditer(
            r'<div[^>]+class="itemHoras\s+itH(\d{2})(\d{2})[^"]*"[^>]*>(.*?)</div>',
            b,
            re.S,
        ):
            dd, mm = int(day_m.group(1)), int(day_m.group(2))
            yr = year_now + 1 if (mm == 1 and start_date[5:7] == "12") else year_now
            date_str = f"{yr:04d}-{mm:02d}-{dd:02d}"
            if not (start_date <= date_str <= end_date):
                continue
            for a_m in re.finditer(
                r'<a[^>]+href="([^"]+)"[^>]*>(\d{2}:\d{2})</a>', day_m.group(3)
            ):
                sessions.append(
                    {
                        "venue_id": venue_id,
                        "date": date_str,
                        "time": a_m.group(2),
                        "version": "V.O.S.",
                        "ticket_url": a_m.group(1),
                        "source": "SADE Cines",
                    }
                )

        if sessions:
            results.append(
                {
                    "key": canonical_film_key(clean_title),
                    "title": clean_title,
                    "title_es": clean_title,
                    "poster": poster,
                    "info_url": info_url,
                    "sessions": sessions,
                }
            )
    return results


def parse_golem_cinema(
    cinema_slug: str, venue_id: str, start_date: str, end_date: str
) -> list[dict[str, Any]]:
    base_url = f"https://www.golem.es/golem/{cinema_slug}"
    first_page = fetch_text(base_url)

    # Discover all date tabs on the page (/golem/{slug}/YYYYMMDD)
    tab_dates = sorted(
        set(re.findall(rf"/golem/{re.escape(cinema_slug)}/(\d{{8}})", first_page))
    )
    # Include today's active date
    active_m = re.search(r"(\d{2})/(\d{2})/(\d{4})", first_page)
    pages: list[tuple[str, str]] = []
    if active_m:
        d0 = f"{active_m.group(3)}-{active_m.group(2)}-{active_m.group(1)}"
        pages.append((d0, first_page))

    for ymd in tab_dates:
        d_iso = f"{ymd[:4]}-{ymd[4:6]}-{ymd[6:8]}"
        if d_iso == (pages[0][0] if pages else ""):
            continue
        if not (start_date <= d_iso <= end_date):
            continue
        try:
            pages.append((d_iso, fetch_text(f"{base_url}/{ymd}")))
        except Exception:
            pass

    by_title: dict[str, dict[str, Any]] = {}
    for date_iso, html in pages:
        if not (start_date <= date_iso <= end_date):
            continue
        # Find each movie title link and slice until the next movie title link
        matches = list(
            re.finditer(
                r'<a href="(/golem/pelicula/[^"]+)"[^>]*class="txtNegXXL[^"]*"[^>]*>(.*?)</a>',
                html,
                re.S,
            )
        )
        for idx, m in enumerate(matches):
            raw_title = clean_html(m.group(2))
            if not re.search(r"V\.?O\.?S\.?E?", raw_title, re.I):
                continue
            seg_end = matches[idx + 1].start() if idx + 1 < len(matches) else m.end() + 4500
            seg = html[m.start() : min(seg_end, m.end() + 4500)]
            clean_title = re.sub(r"\s*\(V\.?O\.?S\.?E?\.?\)\s*$", "", raw_title, flags=re.I).strip()
            info_url = "https://www.golem.es" + m.group(1)

            poster_m = re.search(r'<img src="(/golem/carteles/[^"]+)"', seg)
            poster = ("https://www.golem.es" + poster_m.group(1)) if poster_m else ""

            # Extract showtimes (11:45, 21:30, etc.)
            # Prefer ticket-linked times; fallback to plain HH:MM inside hora blocks
            times: list[tuple[str, str]] = []
            seen_t: set[str] = set()
            for tm in re.finditer(
                r'(?:href="([^"]*venta[^"]*)"[^>]*>)?\s*(\b[012]\d:[0-5]\d\b)', seg, re.I
            ):
                t_val = tm.group(2)
                if t_val not in seen_t:
                    seen_t.add(t_val)
                    t_url = tm.group(1) or f"{base_url}/{date_iso.replace('-', '')}"
                    if t_url.startswith("/"):
                        t_url = "https://www.golem.es" + t_url
                    times.append((t_val, t_url))

            key = canonical_film_key(clean_title)
            if key not in by_title:
                by_title[key] = {
                    "key": key,
                    "title": clean_title,
                    "title_es": clean_title,
                    "poster": poster,
                    "info_url": info_url,
                    "sessions": [],
                }
            for t_val, t_url in times:
                by_title[key]["sessions"].append(
                    {
                        "venue_id": venue_id,
                        "date": date_iso,
                        "time": t_val,
                        "version": "VOSE",
                        "ticket_url": t_url,
                        "source": "Cines Golem",
                    }
                )
    return list(by_title.values())


def parse_filmoteka_vasca(start_date: str, end_date: str) -> list[dict[str, Any]]:
    url = "https://www.filmoteka.eus/es/programacion"
    page = fetch_text(url)
    city_to_venue = {
        "Vitoria-Gasteiz": "artium_vitoria",
        "Donostia / San Sebastián": "tabakalera_donostia",
        "Bilbao": "bellas_artes_bilbao",
        "Pamplona": "golem_baiona",
    }

    # Each event card is an <li ...><div class="more more--read">
    results: list[dict[str, Any]] = []
    cards = re.split(r'(?=<div class="more more--read")', page)

    for art in cards[1:]:
        if "icon-clock" not in art and not re.search(r"\d{2}/\d{2}/202[67]", art):
            continue
        link_m = re.search(r'href="(https://filmoteka\.eus/es/programacion/[^"]+)"', art)
        info_url = link_m.group(1) if link_m else url
        title_m = re.search(r'<h3[^>]*class="more__title[^"]*"[^>]*>(.*?)</h3>', art, re.S)
        raw_title = clean_html(title_m.group(1)) if title_m else ""
        if not raw_title:
            continue

        # Director + year like (Christopher Nolan, 2014)
        dir_m = re.search(r"\(([^()]+),\s*(\d{4})\)", clean_html(art))
        director = dir_m.group(1).strip() if dir_m else ""
        year = int(dir_m.group(2)) if dir_m else None

        cycle_m = re.search(r"Ciclo:\s*(.*?)(?=\s+Proyección|$)", clean_html(art))
        cycle = cycle_m.group(1).strip() if cycle_m else "Filmoteka Vasca"

        poster_m = re.search(r'<img[^>]+src="([^"]+)"', art)
        poster = poster_m.group(1) if poster_m else ""
        if poster.startswith("/"):
            poster = "https://www.filmoteka.eus" + poster

        # Extract city + date + time pairs
        text = clean_html(art)
        sessions = []
        for city_name, venue_id in city_to_venue.items():
            # Match city name followed closely by DD/MM/YYYY (HH:MM)
            pat = re.escape(city_name) + r"\s+(\d{2})/(\d{2})/(\d{4})\s*\((\d{2}:\d{2})\)"
            for m in re.finditer(pat, text):
                d_iso = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
                if not (start_date <= d_iso <= end_date):
                    continue
                sessions.append(
                    {
                        "venue_id": venue_id,
                        "date": d_iso,
                        "time": m.group(4),
                        "version": "VOSE (Filmoteka)",
                        "ticket_url": info_url,
                        "source": "Euskadiko Filmategia",
                        "cycle": cycle,
                    }
                )

        if sessions:
            # Clean bilingual dash titles like "Brief Encounter -Breve encuentro-"
            en_title = raw_title.split(" -")[0].strip()
            results.append(
                {
                    "key": canonical_film_key(en_title),
                    "title": en_title if en_title.lower() != "interestellar" else "Interstellar",
                    "title_es": raw_title,
                    "year": year,
                    "lang": "en",
                    "genre": cycle,
                    "director": director,
                    "poster": poster,
                    "synopsis": (
                        f"Directed by {director} ({year}). Screened in original version with subtitles "
                        f"as part of {cycle} (Euskadiko Filmategia)."
                        if director
                        else f"Screened in original version with subtitles ({cycle})."
                    ),
                    "info_url": info_url,
                    "sessions": sessions,
                }
            )
    return results


def parse_filmoteca_navarra(start_date: str, end_date: str) -> list[dict[str, Any]]:
    url = "https://www.filmotecanavarra.com/es/programacion.asp"
    page = fetch_text(url, encoding="iso-8859-1")
    month_map = {
        "ENERO": 1, "FEBRERO": 2, "MARZO": 3, "ABRIL": 4,
        "MAYO": 5, "JUNIO": 6, "JULIO": 7, "AGOSTO": 8,
        "SEPTIEMBRE": 9, "OCTUBRE": 10, "NOVIEMBRE": 11, "DICIEMBRE": 12,
    }
    year_now = int(start_date[:4])
    results: list[dict[str, Any]] = []

    # Split cleanly by <div class="item_prog"
    blocks = re.split(r'(?=<div class="item_prog")', page, flags=re.I)

    for b in blocks[1:]:
        dia_m = re.search(
            r'<div class="dia"[^>]*>.*?<span[^>]*>(\d{1,2})</span>\s*<b>([^<]+)</b>',
            b,
            re.S | re.I,
        )
        if not dia_m:
            continue
        dd = int(dia_m.group(1))
        month_name = dia_m.group(2).strip().upper()
        if month_name not in month_map:
            continue
        mm = month_map[month_name]
        yr = year_now + 1 if (mm == 1 and start_date[5:7] == "12") else year_now
        d_iso = f"{yr:04d}-{mm:02d}-{dd:02d}"
        if not (start_date <= d_iso <= end_date):
            continue

        info_m = re.search(r'<div class="info"[^>]*>(.*?)</div>\s*</div>', b, re.S | re.I)
        info_html = info_m.group(1) if info_m else b
        ev_m = re.search(r'<a href="(evento\.asp[^"]+)"[^>]*>(.*?)</a>', info_html, re.S | re.I)
        if not ev_m:
            continue
        full_title = clean_html(ev_m.group(2))
        info_url = "https://www.filmotecanavarra.com/es/" + html_lib.unescape(ev_m.group(1)).lstrip("/")
        cyc_m = re.search(r'<a href="ciclo\.asp[^"]+"[^>]*>(.*?)</a>', info_html, re.S | re.I)
        cycle = clean_html(cyc_m.group(1)) if cyc_m else "Filmoteca de Navarra"
        if "Venta de libros" in cycle or "Venta de libros" in full_title:
            continue

        time_m = re.search(r"\b(\d{1,2}:\d{2})\b", clean_html(info_html))
        time_val = time_m.group(1) if time_m else "19:30"

        year_m = re.search(r"(\d{4})", full_title)
        year = int(year_m.group(1)) if year_m else None
        lang = "pl" if "polonia" in full_title.lower() else "other"

        results.append(
            {
                "key": canonical_film_key(full_title.split("(")[0].strip()),
                "title": full_title,
                "title_es": full_title,
                "year": year,
                "lang": lang,
                "genre": cycle,
                "synopsis": f"Screened in original version with Spanish subtitles at Filmoteca de Navarra ({cycle}).",
                "info_url": info_url,
                "sessions": [
                    {
                        "venue_id": "filmoteca_navarra",
                        "date": d_iso,
                        "time": time_val,
                        "version": "VOSE (Filmoteca)",
                        "ticket_url": info_url,
                        "source": "Filmoteca de Navarra",
                        "cycle": cycle,
                    }
                ],
            }
        )
    return results


def parse_kulturklik(start_date: str, end_date: str) -> list[dict[str, Any]]:
    """Fetch Basque Government Kulturklik Open Data cinema events (type=9) and keep VOSE/VO/cineclub."""
    all_items: list[dict[str, Any]] = []
    for p in range(1, 5):
        u = f"https://api.euskadi.eus/culture/events/v1.0/events/upcoming?type=9&_elements=100&_page={p}"
        data = json.loads(fetch_text(u))
        items = data.get("items", [])
        all_items.extend(items)
        if len(items) < 100 or p >= data.get("totalPages", 1):
            break

    vose_kw = re.compile(
        r"\b(vose|v\.o\.s\.e|v\.o\.s|vos|jba|jatorrizko bertsio|versi[oó]n original|subtitul|azpititul)\b",
        re.I,
    )

    results: list[dict[str, Any]] = []
    seen_event_keys: set[tuple[str, str, str]] = set()

    for it in all_items:
        d_iso = (it.get("startDate") or "")[:10]
        if not (start_date <= d_iso <= end_date):
            continue
        est = (it.get("establishmentEs") or "").strip()
        mun = (it.get("municipalityEs") or "").strip()
        name_es = (it.get("nameEs") or "").strip()
        desc_es = clean_html(it.get("descriptionEs") or "")
        lang_code = (it.get("language") or "").strip().upper()

        # Skip streaming-only / non-physical entries or kids' Zinetxiki animation festival
        if not mun or est.lower() == "netflix":
            continue
        if "zinetxiki" in name_es.lower() or "kameleoiak gara" in name_es.lower():
            continue

        # Decide if this is an OST / VOSE / foreign-language original version screening
        blob = f"{name_es} {desc_es} {it.get('descriptionEu') or ''}"
        has_vose_kw = bool(vose_kw.search(blob))
        is_foreign_lang = lang_code in {"EN", "FR", "DE", "IT", "OO", "VS"}
        is_known_foreign_cineclub = (
            ("cineclub" in name_es.lower() or "cine club" in name_es.lower())
            and any(k in (name_es + " " + desc_es).lower() for k in [
                "memento", "succederà", "coward", "fatherland", "puedes verlo todo"
            ])
        )
        is_tabakalera_or_cineclub = any(
            k in (est + " " + name_es).lower()
            for k in ["tabakalera", "cineclub", "cine club", "zineklub", "zinemateka", "cinecito", "zinemabarri", "vídeo-fórum"]
        )

        # Require explicit VOSE/subtitles mention, foreign language tag, or verified foreign cineclub title
        if not (has_vose_kw or is_foreign_lang or is_known_foreign_cineclub):
            continue
        # Exclude Spanish/Basque-language commercial local screenings tagged "VI" (bilingual ES/EU) without VOSE
        if lang_code == "VI" and not has_vose_kw:
            continue
        # Exclude pure Basque/Spanish films at Tabakalera unless foreign/VOSE
        if lang_code in {"ES", "EU"} and not has_vose_kw and not is_known_foreign_cineclub:
            continue

        # Map venue
        venue_id = None
        est_l = est.lower()
        mun_l = mun.lower()
        if "seminarixoa" in est_l or "bergara" in mun_l:
            venue_id = "seminarixoa_bergara"
        elif "ermua" in est_l or "ermua" in mun_l:
            venue_id = "ermua_antzokia"
        elif "zugaza" in est_l or "durango" in mun_l:
            venue_id = "zugaza_durango"
        elif "serantes" in est_l or "santurtzi" in mun_l:
            venue_id = "serantes_santurtzi"
        elif "cinecito" in est_l or ("vitoria" in mun_l and "artium" not in est_l):
            venue_id = "el_cinecito_vitoria"
        elif "artium" in est_l:
            venue_id = "artium_vitoria"
        elif "tabakalera" in est_l:
            venue_id = "tabakalera_donostia"
        elif "trueba" in est_l:
            venue_id = "trueba_donostia"
        elif "egia" in est_l:
            venue_id = "egia_donostia"
        elif "okendo" in est_l:
            venue_id = "okendo_donostia"
        elif "donostia" in mun_l:
            venue_id = "donostia_kultura"
        elif "indautxu" in est_l or "fas" in name_es.lower():
            venue_id = "cineclub_fas_bilbao"
        elif "golem" in est_l or "azkuna" in name_es.lower():
            venue_id = "golem_alhondiga"
        elif "muxikebarri" in est_l or "getxo" in mun_l:
            venue_id = "muxikebarri_getxo"
        elif "hondarribia" in mun_l:
            venue_id = "hondarribia_kultura"

        if not venue_id or VENUES[venue_id]["distance_km"] > RADIUS_KM:
            continue

        # Extract time HH:MM from openingHoursEs
        hrs = str(it.get("openingHoursEs") or "")
        time_m = re.search(r"(\d{1,2})[:;.](\d{2})", hrs)
        time_val = f"{int(time_m.group(1)):02d}:{time_m.group(2)}" if time_m else "19:00"

        # Clean film title (extract quoted title if present)
        q_m = re.search(r'["«“]([^"»”]{2,80})["»”]', name_es)
        clean_title = q_m.group(1).strip() if q_m else name_es
        if clean_title.isupper() and len(clean_title) > 3:
            clean_title = clean_title.title()
        # Keep cycle prefix as context
        cycle = name_es.split(":")[0].strip() if ":" in name_es else (est or "Cineclub")
        if cycle == clean_title:
            cycle = est or "Kulturklik"

        # Deduplicate duplicate Kulturklik entries (e.g. Nosferatu "Animalia" listed twice on Jan 13)
        dedup_k = (canonical_film_key(clean_title), venue_id, d_iso)
        if dedup_k in seen_event_keys:
            continue
        seen_event_keys.add(dedup_k)

        # Infer original language
        lang_map = {"EN": "en", "FR": "fr", "DE": "de", "IT": "it", "ES": "es", "EU": "eu"}
        lang = lang_map.get(lang_code, "other")
        if "alemán" in (name_es + " " + desc_es).lower() or "fukushima" in clean_title.lower() or "karla" in clean_title.lower():
            lang = "de"
        elif "rigoletto" in clean_title.lower() or "succederà" in clean_title.lower():
            lang = "it"
        elif "comer, beber, amar" in clean_title.lower():
            lang = "zh"
        elif "hope" in clean_title.lower() and "getxo" in mun_l:
            lang = "no"
        elif "animalia" in clean_title.lower() or "coward" in clean_title.lower():
            lang = "fr"
        elif "white snail" in clean_title.lower():
            lang = "de"
        elif "fatherland" in clean_title.lower() or "memento" in clean_title.lower():
            lang = "en"

        # Poster
        imgs = it.get("images") or []
        poster = imgs[0].get("imageUrl", "") if imgs else ""
        info_url = it.get("sourceUrlEs") or it.get("urlEventEs") or VENUES[venue_id]["url"]

        synopsis = desc_es[:280].rsplit(" ", 1)[0] + ("…" if len(desc_es) > 280 else "") if desc_es else f"Screened at {VENUES[venue_id]['name']} ({cycle})."

        results.append(
            {
                "key": canonical_film_key(clean_title),
                "title": clean_title,
                "title_es": name_es,
                "lang": lang,
                "genre": cycle,
                "poster": poster,
                "synopsis": synopsis,
                "info_url": info_url,
                "sessions": [
                    {
                        "venue_id": venue_id,
                        "date": d_iso,
                        "time": time_val,
                        "version": "VOSE / JBA",
                        "ticket_url": info_url,
                        "source": "Kulturklik (Euskadi Open Data)",
                        "cycle": cycle,
                    }
                ],
            }
        )
    return results


def merge_films(all_records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}

    for rec in all_records:
        k = rec["key"]
        if k not in merged:
            merged[k] = {
                "id": k,
                "title": rec.get("title", ""),
                "title_es": rec.get("title_es", rec.get("title", "")),
                "year": rec.get("year"),
                "origin": rec.get("origin", ""),
                "lang": rec.get("lang", "other"),
                "runtime": rec.get("runtime"),
                "genre": rec.get("genre", ""),
                "score": rec.get("score"),
                "is_new": bool(rec.get("is_new")),
                "poster": rec.get("poster", ""),
                "synopsis": rec.get("synopsis", ""),
                "info_url": rec.get("info_url", ""),
                "sessions": [],
                "_seen_sessions": {},
            }
        else:
            cur = merged[k]
            # Prefer whatson/English title when merging with Spanish-only sources
            if rec.get("score") is not None and rec.get("title"):
                cur["title"] = rec["title"]
            if rec.get("title_es") and not cur.get("title_es"):
                cur["title_es"] = rec["title_es"]
            # Prefer richer metadata (whatson/filmoteka over bare scraper)
            if not cur["year"] and rec.get("year"):
                cur["year"] = rec["year"]
            if not cur["runtime"] and rec.get("runtime"):
                cur["runtime"] = rec["runtime"]
            if not cur["score"] and rec.get("score"):
                cur["score"] = rec["score"]
            if not cur["genre"] and rec.get("genre"):
                cur["genre"] = rec["genre"]
            if not cur["origin"] and rec.get("origin"):
                cur["origin"] = rec["origin"]
            if cur["lang"] == "other" and rec.get("lang") and rec["lang"] != "other":
                cur["lang"] = rec["lang"]
            if (not cur["poster"] or "tmdb.org" not in cur["poster"]) and rec.get("poster"):
                if "tmdb.org" in rec["poster"] or not cur["poster"]:
                    cur["poster"] = rec["poster"]
            if len(rec.get("synopsis", "")) > len(cur.get("synopsis", "")):
                cur["synopsis"] = rec["synopsis"]
            if rec.get("is_new"):
                cur["is_new"] = True

        cur = merged[k]
        for s in rec.get("sessions", []):
            sk = (s["venue_id"], s["date"], s["time"])
            if sk not in cur["_seen_sessions"]:
                cur["_seen_sessions"][sk] = s
                cur["sessions"].append(s)
            else:
                # Upgrade ticket URL if new source has direct admit-one / venta link
                existing = cur["_seen_sessions"][sk]
                if "admit-one" in s.get("ticket_url", "") or "venta" in s.get("ticket_url", ""):
                    existing["ticket_url"] = s["ticket_url"]

    out = []
    for f in merged.values():
        f.pop("_seen_sessions", None)
        f["lang_label"] = LANG_NAMES.get(f["lang"], "Original / Multi")
        # Sort sessions by date, time, distance
        f["sessions"].sort(
            key=lambda s: (s["date"], s["time"], VENUES[s["venue_id"]]["distance_km"])
        )
        f["min_distance_km"] = min(
            VENUES[s["venue_id"]]["distance_km"] for s in f["sessions"]
        )
        f["first_date"] = f["sessions"][0]["date"]
        f["last_date"] = f["sessions"][-1]["date"]
        f["session_count"] = len(f["sessions"])
        f["cities"] = sorted(
            set(VENUES[s["venue_id"]]["city"] for s in f["sessions"]),
            key=lambda c: min(
                VENUES[s["venue_id"]]["distance_km"]
                for s in f["sessions"]
                if VENUES[s["venue_id"]]["city"] == c
            ),
        )
        out.append(f)

    # Sort films: closest upcoming date first, then highest score / closest distance
    out.sort(key=lambda f: (f["first_date"], f["min_distance_km"], -(f["score"] or 0)))
    return out


def collect_all() -> dict[str, Any]:
    today = dt.date.today()
    end_day = today + dt.timedelta(days=WINDOW_DAYS)
    start_str = today.isoformat()
    end_str = end_day.isoformat()

    tasks = [
        ("whatson_bilbao", lambda: parse_whatson("bilbao", start_str, end_str)),
        ("whatson_donostia", lambda: parse_whatson("san-sebastian", start_str, end_str)),
        ("sade_vos", lambda: parse_sade(start_str, end_str)),
        ("golem_alhondiga", lambda: parse_golem_cinema("golem-alhondiga", "golem_alhondiga", start_str, end_str)),
        ("golem_yamaguchi", lambda: parse_golem_cinema("golem-yamaguchi", "golem_yamaguchi", start_str, end_str)),
        ("golem_baiona", lambda: parse_golem_cinema("golem-baiona", "golem_baiona", start_str, end_str)),
        ("golem_la_morea", lambda: parse_golem_cinema("golem-la-morea", "golem_la_morea", start_str, end_str)),
        ("filmoteka_vasca", lambda: parse_filmoteka_vasca(start_str, end_str)),
        ("filmoteca_navarra", lambda: parse_filmoteca_navarra(start_str, end_str)),
        ("kulturklik", lambda: parse_kulturklik(start_str, end_str)),
    ]

    all_records: list[dict[str, Any]] = []
    source_status: list[dict[str, Any]] = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        fut_map = {ex.submit(fn): name for name, fn in tasks}
        for fut in concurrent.futures.as_completed(fut_map):
            name = fut_map[fut]
            try:
                recs = fut.result()
                sess_n = sum(len(r.get("sessions", [])) for r in recs)
                all_records.extend(recs)
                source_status.append(
                    {"source": name, "ok": True, "films": len(recs), "sessions": sess_n}
                )
            except Exception as e:
                source_status.append({"source": name, "ok": False, "error": str(e)})

    source_status.sort(key=lambda x: x["source"])
    films = merge_films(all_records)

    # Keep only venues that have at least one session in the window
    active_venue_ids = {s["venue_id"] for f in films for s in f["sessions"]}
    active_venues = {
        vid: {**VENUES[vid], "id": vid}
        for vid in sorted(active_venue_ids, key=lambda v: VENUES[v]["distance_km"])
    }

    total_sessions = sum(f["session_count"] for f in films)

    return {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "origin": {"name": "Oñati", "lat": ONATI_LAT, "lon": ONATI_LON},
        "radius_km": RADIUS_KM,
        "window_start": start_str,
        "window_end": end_str,
        "window_days": WINDOW_DAYS,
        "summary": {
            "film_count": len(films),
            "session_count": total_sessions,
            "venue_count": len(active_venues),
            "city_count": len({v["city"] for v in active_venues.values()}),
            "closest_km": min((v["distance_km"] for v in active_venues.values()), default=0),
        },
        "sources": source_status,
        "venues": active_venues,
        "films": films,
    }


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    data_dir = base_dir / "data"
    data_dir.mkdir(exist_ok=True)
    out_json = data_dir / "ost_films.json"

    payload = collect_all()
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # Also write JS data module so standalone index.html works over file:// without CORS
    out_js = data_dir / "ost_films.js"
    out_js.write_text(
        "window.OST_FILMS_DATA = " + json.dumps(payload, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )

    s = payload["summary"]
    print(
        f"Fetched {s['film_count']} OST/VOSE films · {s['session_count']} screenings · "
        f"{s['venue_count']} venues across {s['city_count']} cities "
        f"(window {payload['window_start']} to {payload['window_end']}, ≤{RADIUS_KM:.0f} km from Oñati)"
    )
    for src in payload["sources"]:
        if src["ok"]:
            print(f"  [OK]  {src['source']:20s} films={src['films']:2d} sessions={src['sessions']:3d}")
        else:
            print(f"  [ERR] {src['source']:20s} {src['error']}")


if __name__ == "__main__":
    main()
