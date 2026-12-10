# Olive & Olive-Mill Supply-Chain Smart Planner
مخطط ذكي لسلاسل إمداد الزيتون والمعاصر (جنين، طوباس والأغوار الشمالية، نابلس)

Final project for *Spatial Data Analysis* (An-Najah National University, Dr. Ihab Hijazi).

An Arabic AI assistant over a PostGIS database: a **read-only MCP server** (21 tools), **RAG with citations** over Palestinian
laws/instructions and studies, a PCBS indicator tool, a local Ollama LLM, and an Arabic website (map of 47 layers + floating chat + siting advisor).

## Contents
| Path | What |
|---|---|
| `mcp_server/olive_mcp_server.py` | read-only MCP server (21 tools: mills, terrain, service areas, site suitability, siting advisor, PCBS, documents) |
| `mcp_server/rag_ingest.py`, `rag_text.py` | document ingestion (article-level chunking) and Arabic text normalisation |
| `mcp_server/rag_tests.py` | 25 Arabic/English retrieval tests (`rag_test_report.md`) |
| `mcp_server/try_tools.py` | manual menu to try every tool |
| `mcp_server/README_AR.md` | setup and usage notes (Arabic) |
| `rag_docs/*.meta.json`, `*.txt` | document metadata and the text-only laws (PDFs are not committed) |
| `pcbs/` | PCBS population tables and SQL |
| `ui/` | website (Starlette + Leaflet), MCP client bridge, local-LLM client, siting advisor |
| `scripts/`, `docs/SETUP_AR.md` | DB backup/restore scripts and the full setup guide (Arabic) |
| `*_mills*.gpkg`, `olive_gis.qgz` | mill layers and the QGIS project |

## Not in the repository
Database contents, DEM/climate rasters, large GIS data, OSM extracts, PDFs, and all credentials (`.env`, `.env.rag`;
see `mcp_server/.env.example`). Data sources: PCBS, OpenStreetMap, UNEP-WDPCA (EQA 2023), OCHA/HDX, Copernicus GLO-30, WorldClim.

## Run
Full steps: **docs/SETUP_AR.md**. Short version: restore the DB (`scripts/restore_db.bat`), fill `mcp_server/.env`, install libs
(`pip install --target mcp_server/libs -r requirements.txt` with QGIS Python), `ollama pull qwen3.5:4b`, run `run_ui.bat`, open http://127.0.0.1:8000.
The website starts the MCP server itself over stdio.

## Known limits
- The mill layer is a partial sample (about 30 mills vs 116 in PCBS 2019), so gap/service analyses are overstated.
- Site-suitability weights and exclusion distances (spring 500 m, stream 200 m) are assumptions, not legal values.
- Official structure plans were not available; the EQA biodiversity instructions (300 m / 300-500 m) need EQA confirmation for mills.
