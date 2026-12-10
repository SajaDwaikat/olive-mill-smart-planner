"""Olive supply-chain GIS MCP server (read-only).

Design rules:
  * connects as role olive_ro (SELECT only, default_transaction_read_only, 15 s timeout)
  * NO free SQL: every tool is a fixed, parameterised query; table names come from a whitelist
  * spatial outputs are GeoJSON in EPSG:4326 (geometry simplified), capped at MAX_ROWS
"""
import json, os, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE / "libs"))

# find libpq when run outside QGIS: <QGIS>/bin holds libpq.dll
_qbin = Path(sys.executable).resolve().parents[2] / "bin"
if _qbin.exists():
    os.environ["PATH"] = str(_qbin) + os.pathsep + os.environ.get("PATH", "")
    if hasattr(os, "add_dll_directory"):
        os.add_dll_directory(str(_qbin))

# use QGIS's own PROJ database: a PostgreSQL/PostGIS install can set PROJ_LIB to an older, incompatible proj.db
_proj = Path(sys.executable).resolve().parents[2] / "share" / "proj"
if (_proj / "proj.db").exists():
    os.environ["PROJ_LIB"] = os.environ["PROJ_DATA"] = str(_proj)

import psycopg
from mcp.server.mcpserver import MCPServer

# ---- config (.env next to this file) -------------------------------------
for line in (HERE / ".env").read_text().splitlines():
    if "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())

DSN = (f"host={os.environ['PGHOST']} port={os.environ['PGPORT']} "
       f"dbname={os.environ['PGDATABASE']} user={os.environ['PGUSER']} "
       f"password={os.environ['PGPASSWORD']}")
MAX_ROWS = 500
GOVS = {"jenin": "Jenin", "tubas": "Tubas", "nablus": "Nablus",
        "جنين": "Jenin", "طوباس": "Tubas", "نابلس": "Nablus"}

# whitelist of spatial layers exposed to map_layer (table -> columns returned)
LAYERS = {
    "olive_mills": "gid,name_ar,name_en,mill_type,gov,source,confidence,verification,location_precision",
    "olive_groves": "gid,gov",
    "communities": "gid,communityname_arabic,communityname_english,gov,pop,pop_source,pop_2021",
    "osm_springs": "gid", "osm_water_infra": "gid", "osm_protected_areas": "gid", "protected_areas_wdpca": "site_id,name_eng,name,desig_eng,iucn_cat,status,status_yr",
    "osm_forest_scrub": "gid", "osm_agriculture": "gid", "osm_power_lines": "gid",
    "osm_waste_sites": "gid", "osm_separation_barrier": "gid", "osm_waterways": "gid",
    "streams_dem": "gid", "facilities_osm": "gid",
}

mcp = MCPServer("olive-gis")


def q(sql, params=()):
    with psycopg.connect(DSN, autocommit=True) as c:
        c.read_only = True
        cur = c.execute(sql, params)
        cols = [d.name for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]


def gov_of(name):
    if name is None:
        return None
    g = GOVS.get(name.strip().lower()) or GOVS.get(name.strip())
    if not g:
        raise ValueError("gov must be one of: jenin, tubas, nablus")
    return g


def fc(rows, geom="g"):
    feats = [{"type": "Feature", "geometry": json.loads(r.pop(geom)) if r.get(geom) else None,
              "properties": r} for r in rows]
    return {"type": "FeatureCollection", "features": feats, "count": len(feats)}


@mcp.tool()
def list_layers() -> list:
    """Layer catalogue: names, sources, dates, coverage, notes."""
    return q("select layer_name,table_name,geometry_type,feature_count,coverage,source,source_date,notes "
             "from clean.layer_catalogue order by layer_name")


@mcp.tool()
def mills_in_governorate(gov: str, confidence: str | None = None) -> dict:
    """Olive mills of a governorate (jenin|tubas|nablus) as GeoJSON. Optional confidence: high|medium|low."""
    g = gov_of(gov)
    sql = ("select gid,name_ar,name_en,mill_type,gov,source,confidence,verification,location_precision,"
           "ST_AsGeoJSON(ST_Transform(geom,4326),6) g from clean.olive_mills where gov=%s")
    p = [g]
    if confidence:
        sql += " and confidence=%s"; p.append(confidence)
    return fc(q(sql + " order by gid limit %s", p + [MAX_ROWS]))


@mcp.tool()
def mills_near_point(lon: float, lat: float, radius_km: float = 5.0) -> list:
    """Mills within radius_km of a WGS84 point, nearest first, with distance in km."""
    radius_km = min(max(radius_km, 0.1), 50)
    return q("""with p as (select ST_Transform(ST_SetSRID(ST_MakePoint(%s,%s),4326),28191) g)
        select m.gid,m.name_ar,m.gov,m.confidence,round((ST_Distance(m.geom,p.g)/1000)::numeric,2) dist_km
        from clean.olive_mills m,p where ST_DWithin(m.geom,p.g,%s) order by dist_km limit 50""",
             (lon, lat, radius_km * 1000))


@mcp.tool()
def mills_near_community(community: str, radius_km: float = 5.0) -> list:
    """Mills within radius_km of the centroid of a community (Arabic or English name, partial match)."""
    radius_km = min(max(radius_km, 0.1), 50)
    cols = q("select column_name from information_schema.columns where table_schema='clean' and table_name='communities'")
    names = [c["column_name"] for c in cols if c["column_name"] in ("communityname_arabic", "communityname_english")]
    if not names:
        raise ValueError("communities has no name column")
    where = " or ".join(f"c.{n} ilike %s" for n in names)
    return q(f"""select c.{names[0]} community, m.gid mill_gid, m.name_ar, m.gov,
        round((ST_Distance(m.geom,ST_Centroid(c.geom))/1000)::numeric,2) dist_km
        from clean.communities c join clean.olive_mills m on ST_DWithin(m.geom,ST_Centroid(c.geom),%s)
        where {where} order by c.{names[0]}, dist_km limit 100""",
             [radius_km * 1000] + [f"%{community}%"] * len(names))


@mcp.tool()
def pcbs_population(gov: str | None = None, year: int = 2021, top: int = 20) -> list:
    """PCBS population per locality (2017-2021 only), largest first."""
    top = min(max(top, 1), 100)
    sql = "select gov,loc_name,year,population from clean.pcbs_population where year=%s and row_type is not null"
    p = [year]
    if gov:
        sql += " and gov=%s"; p.append(gov_of(gov))
    return q(sql + " order by population desc nulls last limit %s", p + [top])


@mcp.tool()
def pcbs_olive_press_stats(region: str | None = None) -> list:
    """PCBS 2019 olive-press survey (counts, employment, olives/oil tonnes, waste & zibar disposal).
    region examples: Nablus, 'Jenin and Tubas' (merged by PCBS), Tulkarm, 'West Bank'."""
    if region:
        return q("select * from clean.pcbs_olive_presses_2019 where name_en ilike %s or name_ar ilike %s",
                 (f"%{region}%", f"%{region}%"))
    return q("select * from clean.pcbs_olive_presses_2019 order by gid")


@mcp.tool()
def mill_data_coverage() -> list:
    """Honest completeness check: mills in the database vs PCBS 2019 official counts."""
    return q("""select 'Jenin+Tubas' area,(select count(*) from clean.olive_mills where gov in ('Jenin','Tubas')) in_db,
        (select total from clean.pcbs_olive_presses_2019 where name_en like 'Jenin%%') pcbs_total
        union all select 'Nablus',(select count(*) from clean.olive_mills where gov='Nablus'),
        (select total from clean.pcbs_olive_presses_2019 where name_en='Nablus')""")


@mcp.tool()
def mills_near_hazard(kind: str, distance_m: float = 500) -> list:
    """Mills closer than distance_m to a feature type: springs | water_infra | protected_areas (OSM + EQA/UNEP-WDPCA) | waterways.
    Useful for environmental screening of zibar (olive wastewater) impact."""
    tbl = {"springs": "osm_springs", "water_infra": "osm_water_infra",
           "protected_areas": "osm_protected_areas", "waterways": "osm_waterways"}.get(kind)
    if not tbl:
        raise ValueError("kind must be springs|water_infra|protected_areas|waterways")
    d = min(max(distance_m, 10), 5000)
    src = f"clean.{tbl}"
    if kind == "protected_areas":  # OSM + UNEP-WDPCA (EQA) protected areas together
        src = "(select geom from clean.osm_protected_areas union all select geom from clean.protected_areas_wdpca)"
    return q(f"""select m.gid,m.name_ar,m.gov,m.confidence,
        round(min(ST_Distance(m.geom,t.geom))::numeric) dist_m
        from clean.olive_mills m join {src} t on ST_DWithin(m.geom,t.geom,%s)
        group by m.gid,m.name_ar,m.gov,m.confidence order by dist_m limit 100""", (d,))


RASTERS = {  # name -> (path relative to Olive-gis, unit)
    "elevation_m": ("dem/dem_30m.tif", "m"),
    "slope_deg": ("dem/slope_deg.tif", "deg"),
    "aspect_deg": ("dem/aspect_deg.tif", "deg"),
    "flow_accum_cells": ("dem/flow_accum.tif", "cells"),
    "annual_rain_mm": ("climate/annual_rain_mm_worldclim.tif", "mm (coarse ~18 km)"),
    "annual_temp_c": ("climate/annual_temp_c_worldclim.tif", "C (coarse ~18 km)"),
}


def _sample(lon, lat):
    from osgeo import gdal, osr
    gdal.UseExceptions(); osr.UseExceptions()
    src = osr.SpatialReference(); src.ImportFromEPSG(4326)
    src.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    dst = osr.SpatialReference(); dst.ImportFromEPSG(28191)
    dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    x, y, _ = osr.CoordinateTransformation(src, dst).TransformPoint(lon, lat)
    out = {"x_28191": round(x, 1), "y_28191": round(y, 1)}
    for k, (rel, unit) in RASTERS.items():
        ds = gdal.Open(str(HERE.parent / rel))
        gt = ds.GetGeoTransform(); b = ds.GetRasterBand(1)
        ix, iy = int((x - gt[0]) / gt[1]), int((y - gt[3]) / gt[5])
        if 0 <= ix < ds.RasterXSize and 0 <= iy < ds.RasterYSize:
            v = float(b.ReadAsArray(ix, iy, 1, 1)[0, 0])
            nd = b.GetNoDataValue()
            out[k] = None if nd is not None and v == nd else round(v, 1)
        else:
            out[k] = None
        out[k + "_unit"] = unit
    return out


@mcp.tool()
def terrain_at_point(lon: float, lat: float) -> dict:
    """Elevation (m), slope, aspect, flow accumulation, annual rain and temperature at a WGS84 point.
    Rain/temperature are coarse (~18 km WorldClim): regional trend only."""
    return _sample(lon, lat)


@mcp.tool()
def mill_terrain(mill_gid: int) -> dict:
    """Terrain and climate at an existing mill (by gid)."""
    r = q("select name_ar, ST_X(ST_Transform(geom,4326)) lon, ST_Y(ST_Transform(geom,4326)) lat "
          "from clean.olive_mills where gid=%s", (mill_gid,))
    if not r:
        raise ValueError("unknown mill gid")
    return {"mill": r[0]["name_ar"], **_sample(r[0]["lon"], r[0]["lat"])}


@mcp.tool()
def service_gaps(gov: str | None = None, access_class: str = "gap_over_10km", top: int = 30) -> list:
    """Communities by distance to nearest mill. access_class: served_5km | served_10km | gap_over_10km.
    CAUTION: the mill layer is a partial sample (see mill_data_coverage), so gaps are overstated."""
    if access_class not in ("served_5km", "served_10km", "gap_over_10km"):
        raise ValueError("bad access_class")
    sql = ("select name_ar,name_en,gov,pop,nearest_mill_name,nearest_mill_km,mills_5km,mills_10km "
           "from analysis.community_mill_access where access_class=%s")
    p = [access_class]
    if gov:
        sql += " and gov=%s"; p.append(gov_of(gov))
    return q(sql + " order by pop desc nulls last limit %s", p + [min(max(top, 1), 100)])


@mcp.tool()
def mill_service_area(mill_gid: int, km: int = 5) -> dict:
    """Service-area buffer (3|5|10 km) of a mill as GeoJSON with communities, population and grove km2 inside."""
    if km not in (3, 5, 10):
        raise ValueError("km must be 3, 5 or 10")
    return fc(q("select mill_gid,name_ar,gov,km,communities,population,grove_km2,"
                "ST_AsGeoJSON(ST_Transform(geom,4326),5) g from analysis.mill_service_area "
                "where mill_gid=%s and km=%s", (mill_gid, km)))


@mcp.tool()
def mill_environment_screening(only_flagged: bool = True) -> list:
    """Per-mill screening for zibar (olive wastewater) risk: distance to springs, streams, protected areas,
    buildings within 100 m, and a flag text."""
    sql = ("select mill_gid,name_ar,gov,confidence,spring_m,waterway_m,dem_stream_m,protected_m,buildings_100m,flag "
           "from analysis.mill_env_screening")
    if only_flagged:
        sql += " where flag<>''"
    return q(sql + " order by mill_gid")


@mcp.tool()
def best_new_mill_sites(gov: str | None = None, top: int = 10) -> dict:
    """Top candidate sites for a NEW mill from the multi-criteria grid (500 m). Score 0-100:
    30% olive-grove proximity, 20% paved-road access, 15% gentle slope, 20% distance from existing mills,
    15% proximity to communities. Hard exclusions: slope>15 deg, spring<500 m, stream<200 m, protected area,
    community<300 m, dense buildings. Candidates only: not a site survey."""
    sql = ("select gid,gov,score,suit_class,round(d_grove::numeric) grove_m,round(d_road::numeric) road_m,"
           "round(d_comm::numeric) community_m,round(d_mill::numeric) nearest_mill_m,round(slope_deg::numeric,1) slope_deg,"
           "round(elev_m::numeric) elev_m,ST_AsGeoJSON(ST_Transform(geom,4326),6) g from analysis.site_suitability "
           "where excluded is null")
    p = []
    if gov:
        sql += " and gov=%s"; p.append(gov_of(gov))
    return fc(q(sql + " order by score desc limit %s", p + [min(max(top, 1), 50)]))


_GENERIC_TITLE = {"قانون", "تعليمات", "نظام", "قرار", "رقم", "لسنه", "لسنة", "وتعديلاته", "تعديل", "مادة", "ماده", "بشان", "بخصوص",
                  "الجريده", "الرسميه", "عدد", "law", "regulation", "instructions", "the", "of"}
_DOC_WORDS = {"قانون", "تعليمات", "نظام", "قرار", "لايحه", "مسح", "استراتيجيه", "استراتيجية", "دراسه", "دراسة", "تقرير", "سياسه", "سياسة", "law", "regulation", "instructions", "decree", "survey", "strategy", "study", "report", "policy"}


def _named_docs(query: str) -> list:
    """If the question names a document type (law/instructions/...), return ids of documents whose title shares a
    distinctive word with the question, so that e.g. 'penalty in the agriculture law' prefers that law."""
    import re
    from rag_text import norm, lex, STOP
    words = [lex(w) for w in re.split(r"\s+", norm(query)) if lex(w)]
    dw = {norm(w) for w in _DOC_WORDS}
    if not ({w for w in words} & dw or {w[2:] for w in words if w.startswith('ال')} & dw):
        return []
    gen = {norm(w) for w in _GENERIC_TITLE}
    def stem(w):
        for pre in ("وال", "بال", "لل", "ال", "و"):
            if w.startswith(pre) and len(w) > len(pre) + 2:
                return w[len(pre):]
        return w
    qw = {stem(w) for w in words if len(w) > 2 and w not in STOP and w not in gen}
    ids = []
    for d in q("select id,title from rag.documents"):
        tw = {stem(lex(x)) for x in re.split(r"[\s\-_()\[\]]+", norm(d["title"])) if lex(x)}
        if qw & (tw - gen):
            ids.append(d["id"])
    return ids


def _search(query: str, top: int = 6, doc_type: str | None = None) -> list:
    from rag_text import build_queries, group_queries
    top = min(max(top, 1), 12)
    strict, loose = build_queries(query)
    if not strict:
        raise ValueError("query has no searchable words")
    from rag_text import words_query, medium_query
    named = _named_docs(query)
    wq = words_query(query) or loose
    # gate: strict (all concepts) if it finds >=3 passages, else medium (any two clauses), else loose (any word)
    gate, mode = strict, "all concepts matched"
    flt0, extra = ("and d.doc_type=%s", [doc_type]) if doc_type else ("", [])
    def cnt(tq):
        return q("select count(*) n from rag.chunks c join rag.documents d on d.id=c.doc_id where c.tsv @@ to_tsquery('simple', %s) " + flt0,
                 [tq] + extra)[0]["n"]
    if cnt(strict) < 3:
        mq = medium_query(query)
        if mq and cnt(mq) >= 3:
            gate, mode = mq, "partial matches included"
        else:
            gate, mode = loose, "partial matches included"
    base = """select d.id doc_id,d.file_name,d.title,d.issuer,d.doc_date,d.doc_type,c.page,c.section,
        round(((0.3 * ts_rank_cd(c.tsv, to_tsquery('simple', %s), CASE WHEN d.doc_type IN ('regulation','law') THEN 0 ELSE 1 END)
                + 3 * ts_rank_cd(c.tsv, to_tsquery('simple', %s), CASE WHEN d.doc_type IN ('regulation','law') THEN 0 ELSE 1 END))
        * CASE d.doc_type WHEN 'regulation' THEN 2.0 WHEN 'law' THEN 1.8 WHEN 'strategy' THEN 1.2 WHEN 'statistics' THEN 1.0 WHEN 'gazette' THEN 0.5 ELSE 0.8 END
        * CASE WHEN position('استُبدلت' in d.title)>0 THEN 0.4 ELSE 1 END
        * CASE WHEN d.id = any(%s) THEN 2.5 ELSE 1 END
        * CASE WHEN c.section = 'preamble' THEN 0.3 ELSE 1 END)::numeric,3) score, c.text
        from rag.chunks c join rag.documents d on d.id=c.doc_id
        where c.tsv @@ to_tsquery('simple', %s) {flt} order by score desc, d.doc_date desc nulls last limit %s"""
    rows = q(base.format(flt=flt0), [loose, wq, named, gate] + extra + [max(80, top * 10)])
    # binding documents (law/regulation) first, then studies; at most 3 passages per document, one per article
    LEGAL = ("regulation", "law")
    if not doc_type:
        rows = [r for r in rows if r["doc_type"] in LEGAL][: top] + [r for r in rows if r["doc_type"] not in LEGAL]
    # cross-document questions: also pull the best legal passage for each concept (e.g. mills AND protected areas)
    if len(group_queries(query)) >= 2 and not doc_type:
        have = {(r["doc_id"], r["section"], r["page"]) for r in rows}
        for gq in group_queries(query):
            ex = q("""select d.id doc_id,d.file_name,d.title,d.issuer,d.doc_date,d.doc_type,c.page,c.section,
                      round((ts_rank_cd(c.tsv, to_tsquery('simple', %s), 1)
                      * CASE WHEN position('استُبدلت' in d.title)>0 THEN 0.4 ELSE 1 END)::numeric,3) score, c.text
                      from rag.chunks c join rag.documents d on d.id=c.doc_id
                      where c.tsv @@ to_tsquery('simple', %s) and d.doc_type in ('regulation','law')
                      order by score desc limit 2""", [gq, gq])
            for r in ex:
                if (r["doc_id"], r["section"], r["page"]) not in have:
                    have.add((r["doc_id"], r["section"], r["page"]))
                    r["via"] = "concept"
                    rows.append(r)
    out, per, seen_sec = [], {}, set()
    for r in rows:
        key = (r["doc_id"], r["section"]) if r["section"] else None
        if key and key in seen_sec:
            continue
        if per.get(r["doc_id"], 0) >= 3:
            continue
        per[r["doc_id"]] = per.get(r["doc_id"], 0) + 1
        if key:
            seen_sec.add(key)
        r["text"] = r["text"][:1800]
        r["match"] = mode
        r["superseded"] = "استُبدلت" in (r["title"] or "")
        out.append(r)
        if len(out) >= top + 3:
            break
    return out


@mcp.tool()
def search_documents(query: str, top: int = 6, doc_type: str | None = None) -> list:
    """Search indexed legal/planning/scientific documents (Arabic or English; Arabic spelling variants and
    synonyms such as zibar/OMW/olive mill wastewater are matched together). Returns passages with title, issuer,
    date, doc_type, page and article/section for citation. doc_type: law|regulation|strategy|study|statistics.
    The corpus is mixed Arabic/English (e.g. Water Law, Environment Law and most studies are English): for an Arabic
    question ALSO search with an English translation of it. If the question names a law or instructions, that document is preferred. Superseded versions are flagged
    (superseded=true) and ranked lower; when several versions exist prefer the newest doc_date and say which you cite."""
    return _search(query, top, doc_type)


@mcp.tool()
def answer_with_sources(query: str, top: int = 5) -> dict:
    """Best tool for legal/regulatory questions (the corpus is mixed Arabic/English: also try an English version of the query). Returns numbered source passages, each with a ready-made Arabic
    citation string (document, article, page, issuer, date). Write the answer ONLY from these passages and cite the
    numbers [1], [2]...; 'confidence' is high/medium/low = how well the question's own words appear in the best passages. If it is 'low', read the passages carefully and answer only if they truly address the question; otherwise say the indexed documents do not cover it.
    Never state a numeric distance/limit that is not in a passage; mark any other figure as an assumption."""
    rows = _search(query, top)
    srcs = []
    for i, r in enumerate(rows, 1):
        parts = [r["title"]]
        if r["section"] and r["section"] != "preamble":
            parts.append(r["section"].replace("art. ", "المادة ") if r["section"].startswith("art. ") else r["section"])
        elif r["section"] == "preamble":
            parts.append("الديباجة")
        if not str(r.get("file_name") or "").lower().endswith(".txt"):
            parts.append(f"ص {r['page']}")
        meta = " - ".join(x for x in [r.get("issuer"), str(r["doc_date"]) if r.get("doc_date") else None] if x)
        srcs.append({"n": i, "citation": "، ".join(parts) + (f" ({meta})" if meta else ""),
                     "doc_type": r["doc_type"], "superseded": r["superseded"], "score": float(r["score"]), "text": r["text"]})
    from rag_text import word_alts, norm as _norm
    wa = word_alts(query)
    def _cov(txt):
        n = _norm(txt)
        return sum(1 for alts in wa if any(a in n for a in alts)) / len(wa) if wa else 1.0
    cov = max((_cov(r["text"]) for r in rows[:3]), default=0.0)
    if not rows:
        conf = "none"
    elif cov < 0.5:
        conf = "low"      # the specific words of the question do not appear in the best passages
    else:
        conf = "high" if rows[0]["match"] == "all concepts matched" else "medium"
    return {"query": query, "confidence": conf, "sources": srcs,
            "instructions": "أجب من المقاطع أعلاه فقط واذكر أرقام المصادر. إن لم يوجد جواب فيها قل ذلك صراحة."}


@mcp.tool()
def list_documents() -> list:
    """Documents available to search_documents (empty until files are placed in rag_docs and indexed)."""
    return q("select d.id,d.title,d.doc_type,d.issuer,d.doc_date,d.lang,count(c.id) chunks from rag.documents d "
             "left join rag.chunks c on c.doc_id=d.id group by d.id order by d.id")


@mcp.tool()
def map_layer(layer: str, gov: str | None = None, limit: int = 200) -> dict:
    """GeoJSON (WGS84, simplified) of a whitelisted layer; optional governorate filter if the layer has a gov column."""
    if layer not in LAYERS:
        raise ValueError("layer must be one of: " + ", ".join(sorted(LAYERS)))
    limit = min(max(limit, 1), MAX_ROWS)
    cols = LAYERS[layer]
    has_gov = bool(q("select 1 from information_schema.columns where table_schema='clean' and table_name=%s and column_name='gov'", (layer,)))
    sql = f"select {cols},ST_AsGeoJSON(ST_Transform(ST_SimplifyPreserveTopology(geom,10),4326),6) g from clean.{layer}"
    p = []
    if gov and has_gov:
        sql += " where gov=%s"; p.append(gov_of(gov))
    return fc(q(sql + " limit %s", p + [limit]))


# ---- siting tools (logic lives in ui/siting.py; read-only connection) ----
sys.path.insert(0, str(HERE.parent / "ui"))
import siting  # noqa: E402


def _ro():
    c = psycopg.connect(DSN, autocommit=True)
    c.read_only = True
    return c


def _center(place, x, y, lon, lat):
    if x is None or y is None:
        return None
    return {"name": place or "الموقع", "x": float(x), "y": float(y), "lon": lon, "lat": lat}


@mcp.tool()
def site_advisor(gov: str | None = None, place: str | None = None, x: float | None = None, y: float | None = None,
                 lon: float | None = None, lat: float | None = None, radius_km: float = 5.0) -> dict:
    """Is the area (village circle given by place + x,y in EPSG:28191, or a governorate, or all) already served by olive mills?
    Returns verdict, mills, underserved communities, up to 5 suggested new mill sites (from site_suitability) and gap area."""
    g = gov_of(gov) if gov else None
    with _ro() as c:
        return siting.site_advisor(c, place=place, gov=g, radius_km=min(max(radius_km, 0.3), 15), center=_center(place, x, y, lon, lat))


@mcp.tool()
def mills_near_place(x: float, y: float, radius_km: float = 5.0) -> list:
    """Olive mills within radius_km of a point given in EPSG:28191 (x,y), nearest first, with distance in km."""
    with _ro() as c:
        return siting.mills_near(c, {"x": float(x), "y": float(y)}, min(max(radius_km, 0.3), 20))


@mcp.tool()
def community_access(name: str) -> dict:
    """Population (2017 census and PCBS 2021 projection), nearest mill and mills within 5/10 km for a community (Arabic name); empty if not analysed."""
    rows = q("select a.pop pop_2017, round(c.pop_2021::numeric) pop_2021, a.nearest_mill_name, a.nearest_mill_km::float nearest_mill_km, "
             "a.mills_5km, a.mills_10km, a.access_class from analysis.community_mill_access a "
             "left join clean.communities c on c.communityname_arabic=a.name_ar where a.name_ar=%s limit 1", (name,))
    return rows[0] if rows else {}


if __name__ == "__main__":
    mcp.run()
