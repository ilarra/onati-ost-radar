# Oñati OST Film Radar

Interactive view of **OST / VOSE / JBA** (original-version with subtitles) film screenings within **80 km of Oñati** (Gipuzkoa, Basque Country) over the next **30 days**.

**Live view:** https://ilarra.github.io/onati-ost-radar/

## What it covers
Aggregates live showtimes within 80 km (Haversine distance from Oñati `43.0333, -2.4167`) across Gipuzkoa, Álava, Bizkaia, and Navarra:

- **Hyper-local & Cineclubs:** Seminarixoa (Cineclub Bergara, 9.4 km), Ermua Antzokia (18.4 km), El Cinecito (Vitoria-Gasteiz), Cineclub Fas (Bilbao), Kresala Zinekluba / Egia / Okendo (Donostia), Muxikebarri (Getxo), Itsas Etxea (Hondarribia)
- **Filmotecas:** Euskadiko Filmategia (Artium Vitoria, Tabakalera Donostia, Museo de Bellas Artes Bilbao, Golem Baiona Pamplona) & Filmoteca de Navarra
- **Arthouse & VOSE Cinemas:** SADE Cines (Antiguo Berri, Príncipe, Trueba), Cines Golem (Alhóndiga, Yamaguchi, Baiona), Niessen Zinemak
- **Commercial Multiplexes:** Cinesa (Urbil, Garbera, Zubiarte, Max Ocio), Cine Yelmo (Artea, Megapark), Ocine Mendibil, Golem La Morea

## Data sources
All data is fetched directly from public endpoints using zero-dependency Python 3 stdlib:
1. [whatson.movie](https://whatson.movie/) (Bilbao & Donostia VOSE listings + metadata)
2. [SADE Cines V.O.S.](https://sadecines.com/fls/cartelera/vos)
3. [Cines Golem](https://www.golem.es/) (Bilbao & Pamplona)
4. [Euskadiko Filmategia](https://www.filmoteka.eus/es/programacion)
5. [Filmoteca de Navarra](https://www.filmotecanavarra.com/es/programacion.asp)
6. [Kulturklik Open Data API](https://api.euskadi.eus/culture/events/v1.0/events) (Basque Government)

## Local usage & refresh
No build step or external dependencies required:

```bash
python3 fetch_ost_films.py
python3 build_thread_view.py
```

Then open `index.html` directly in your browser.

## Automated weekly updates
A GitHub Actions workflow (`.github/workflows/refresh.yml`) runs every **Thursday at 09:00 UTC (10:00 CET)** — right after Spanish/Basque cinemas release their weekly schedules — and can also be triggered manually from the **Actions** tab.
