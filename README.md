# Olive & Olive-Mill Supply-Chain Smart Planner
مخطط ذكي لسلاسل إمداد الزيتون والمعاصر (جنين، طوباس والأغوار الشمالية، نابلس)

Final project for *Spatial Data Analysis* (An-Najah National University, Dr. Ihab Hijazi).

An Arabic AI assistant over a PostGIS database: a **read-only MCP server**, **RAG with citations** over Palestinian
laws/instructions and studies, a PCBS indicator tool, GeoServer layers, and (in progress) an Arabic chat + map UI.

## Contents
| Path | What |
|---|---|
| `mcp_server/olive_mcp_server.py` | read-only MCP server (18 tools: mills, terrain, service areas, site suitability, PCBS, documents) |
| `mcp_server/rag_ingest.py`, `rag_text.py` | document ingestion (article-level chunking) and Arabic text normalisation |
| `mcp_server/rag_tests.py` | 25 Arabic/English retrieval tests (`rag_test_report.md`) |
| `mcp_server/try_tools.py` | manual menu to try every tool |
| `mcp_server/README_AR.md` | setup and usage notes (Arabic) |
| `rag_docs/*.meta.json`, `*.txt` | document metadata and the text-only laws (PDFs are not committed) |
| `pcbs/` | PCBS population tables and SQL |
| `*_mills*.gpkg`, `olive_gis.qgz` | mill layers and the QGIS project |

## Not in the repository
Database contents, DEM/climate rasters, large GIS data, OSM extracts, PDFs, and all credentials (`.env`, `.env.rag`;
see `mcp_server/.env.example`). Data sources: PCBS, OpenStreetMap, UNEP-WDPCA (EQA 2023), OCHA/HDX, Copernicus GLO-30, WorldClim.

## Run
```
pip install -r requirements.txt
python mcp_server/olive_mcp_server.py        # MCP server (stdio)
python mcp_server/rag_tests.py               # retrieval tests
```

## Known limits
- The mill layer is a partial sample (about 30 mills vs 116 in PCBS 2019), so gap/service analyses are overstated.
- Site-suitability weights and exclusion distances (spring 500 m, stream 200 m) are assumptions, not legal values.
- Official structure plans were not available; the EQA biodiversity instructions (300 m / 300-500 m) need EQA confirmation for mills.
