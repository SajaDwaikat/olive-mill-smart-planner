# Olive & Olive-Mill Supply-Chain Smart Planner
مخطط ذكي لسلاسل إمداد الزيتون والمعاصر (جنين، طوباس ، نابلس)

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
| `scripts/` | DB backup/restore scripts |
| `docs/layer_catalogue.pdf` | layer catalogue: the 47 map layers in 7 groups + support tables and rasters (Arabic) |
| `*_mills*.gpkg`, `olive_gis.qgz` | mill layers and the QGIS project |

## Not in the repository
Database contents, DEM/climate rasters, large GIS data, OSM extracts, PDFs, and all credentials (`.env`, `.env.rag`;
see `mcp_server/.env.example`). Data sources: PCBS, OpenStreetMap, UNEP-WDPCA (EQA 2023), OCHA/HDX, Copernicus GLO-30, WorldClim.

## طريقة التشغيل (Run)
**البرامج المطلوبة:** QGIS 3.44 (فيه بايثون)، PostgreSQL 14 مع PostGIS، Ollama، Git.

1. **نزّلي المشروع:** `git clone https://github.com/SajaDwaikat/olive-mill-smart-planner.git`
2. **القاعدة:** بيانات المشروع (576 MB) مش على GitHub. استلمي ملف `olive_gis.dump` من صاحبة المشروع وحطيه بمجلد `backup`، ثم شغّلي `scripts\restore_db.bat` (بيسوي القاعدة والصلاحيات لحاله، وبيسأل عن كلمة سر postgres).
3. **كلمة السر:** انسخي `mcp_server\.env.example` باسم `.env` واكتبي فيه كلمة سر `olive_ro` اللي اخترتيها بالخطوة السابقة.
4. **المكتبات:** `"C:\Program Files\QGIS 3.44.15\apps\Python312\python.exe" -m pip install --target mcp_server\libs -r requirements.txt`
5. **النموذج المحلي:** ثبّتي Ollama ثم `ollama pull qwen3.5:4b`
6. **شغّلي** `run_ui.bat` وافتحي http://127.0.0.1:8000

سيرفر MCP ما بتشغّليه بنفسك: الموقع بيشغّله تلقائياً. أول سؤال بياخد حوالي 6 ثواني، وشرح الـ LLM بياخد 30 إلى 40 ثانية على جهاز بدون كرت شاشة، بس النتيجة (الخريطة والجدول) بتظهر فوراً.

**لو في مشكلة:** `QGIS python not found` عدّلي سطر `QPY` في `run_ui.bat`. الشرح ما بيظهر: تأكدي أن Ollama شغّال. `password authentication failed`: راجعي `.env`.

**أسئلة للتجربة:** أين معاصر جنين؟ / هل تكفي المعاصر الحالية في نابلس؟ / أفضل مكان لبناء معصرة في طوباس / ما شروط ترخيص معصرة الزيتون؟

## كتالوج الطبقات
كل الطبقات الـ47 المعروضة على الموقع (سبع مجموعات) مع الجدول والنوع والمصدر: [docs/layer_catalogue.pdf](docs/layer_catalogue.pdf)

## أسئلة الاختبار
30 سؤالاً عربياً مع المتوقع والنتيجة الفعلية: [tests/test_queries_AR.md](tests/test_queries_AR.md)

## Known limits
- The mill layer is a partial sample (about 30 mills vs 116 in PCBS 2019), so gap/service analyses are overstated.
- Site-suitability weights and exclusion distances (spring 500 m, stream 200 m) are assumptions, not legal values.
- Official structure plans were not available; the EQA biodiversity instructions (300 m / 300-500 m) need EQA confirmation for mills.


## ملفات إضافية
- `tests/test_queries_AR.md` — 30 سؤالًا + التحقق مقابل QGIS + حالات الحدود.
- `docs/mcda_review_AR.md` — مراجعة طبقة ملاءمة المواقع (للدكتور، مع نقطة الأوزان).
- `docs/request_letters_AR.md` — رسائل طلب بيانات (الحكم المحلي، سلطة جودة البيئة، سلطة المياه).
- `geoserver/` — ملفات تنسيق SLD وسكربت `apply_styles.py` لنشر الطبقات على GeoServer (يسأل عن كلمة سر المدير في الطرفية).
- في الواجهة: زر 📍 لاختيار موقع على الخريطة، ويمكن المتابعة بجمل مثل «خليها 800 متر».


## المعمارية والمخططات
**1) المعمارية (Architecture):** المتصفح ← تطبيق الويب ← جسر MCP ← خادم MCP (قراءة فقط) ← قاعدة PostGIS، والنموذج المحلي يصنّف ويشرح، ومصادر البيانات ووثائق RAG تدخل القاعدة بسكربتات الاستيراد.

![المعمارية](docs/diagrams/architecture.png)

**2) مخطط التسلسل (Sequence):** مسار السؤال الواحد من المستخدم حتى الجواب مع البث.

![التسلسل](docs/diagrams/sequence.png)

**3) مخطط النشاط (Activity):** قرارات المعالجة: خارج التغطية، عدد المعاصر، نقطة الخريطة أو المتابعة، تحديد المكان، التوجيه، النموذج المحلي.

![النشاط](docs/diagrams/activity.png)

الملفات بصيغة SVG (قابلة للتكبير) وPNG داخل `docs/diagrams/`، وتُولَّد بـ `scripts/make_diagrams.py`.
