"""Site advisor: is the area already served by mills? if not (or to add capacity) where to build a new one.
Works on a village (radius around it) or a governorate. Uses the project's analysis tables only.
"""
import math

GOV_AR = {"Jenin": "جنين", "Tubas": "طوباس", "Nablus": "نابلس"}
CAVEAT = "مواقع مرشّحة من تحليل متعدد المعايير (أوزان مفترضة)، وليست مسحاً ميدانياً؛ المعاصر في القاعدة عينة جزئية."

def _f(v):
    return float(v) if v is not None else None

def site_advisor(conn, place=None, gov=None, radius_km=5.0, top=5, center=None):
    R = float(radius_km) * 1000
    if place and not center:
        r = conn.execute("""select communityname_arabic, governoratename_arabic, ST_X(geom), ST_Y(geom),
                 ST_X(ST_Transform(geom,4326)), ST_Y(ST_Transform(geom,4326))
                 from clean.communities where communityname_arabic=%s limit 1""", (place,)).fetchone()
        if r:
            center = {"name": r[0], "gov_ar": r[1], "x": _f(r[2]), "y": _f(r[3]), "lon": _f(r[4]), "lat": _f(r[5])}
    if center:
        f, fp = "ST_DWithin(geom, ST_SetSRID(ST_MakePoint(%s,%s),28191), %s)", [center["x"], center["y"], R]
        scope = "%s (نطاق %g كم)" % (center["name"], radius_km)
    elif gov:
        f, fp = "gov = %s", [gov]
        scope = "محافظة " + GOV_AR.get(gov, gov)
    else:
        f, fp = "gov in ('Jenin','Tubas','Nablus')", []
        scope = "جنين وطوباس ونابلس"
    mills = conn.execute(f"""select gid, name_ar, mill_type, confidence, gov, ST_X(ST_Transform(geom,4326)), ST_Y(ST_Transform(geom,4326))
                             from clean.olive_mills where {f}""", fp).fetchall()
    comms = conn.execute(f"""select name_ar, pop, nearest_mill_km::float, access_class, ST_X(ST_Transform(geom,4326)), ST_Y(ST_Transform(geom,4326))
                             from analysis.community_mill_access where {f}""", fp).fetchall()
    n_c = len(comms)
    served = sum(1 for c in comms if c[2] is not None and c[2] <= 5)
    share = round(100 * served / n_c) if n_c else None
    under = sorted([c for c in comms if c[2] is None or c[2] > 5], key=lambda c: -(c[1] or 0))
    sufficient = (len(mills) >= 1 and (share is None or share >= 80))

    # candidate cells
    sel = """select gid, score, suit_class, d_mill, d_grove, d_road, d_comm, d_spring, d_stream, slope_deg, elev_m,
               ST_X(ST_Centroid(geom)), ST_Y(ST_Centroid(geom)),
               ST_X(ST_Transform(ST_Centroid(geom),4326)), ST_Y(ST_Transform(ST_Centroid(geom),4326)), gov
             from analysis.site_suitability"""
    if center and sufficient:
        # area already served: nearest well-suited site for an extra mill (>=3 km from existing mills)
        cond = "ST_DWithin(geom, ST_SetSRID(ST_MakePoint(%s,%s),28191), 15000) and d_mill >= 3000"
        pr = [center["x"], center["y"]]
        order = "ST_Distance(ST_Centroid(geom), ST_SetSRID(ST_MakePoint(%s,%s),28191)) asc"
        cells = conn.execute(f"{sel} where suit_class = 'high' and {cond} order by {order} limit 600", pr + pr).fetchall()
        if not cells:
            cells = conn.execute(f"{sel} where suit_class in ('high','medium') and {cond} order by {order} limit 600", pr + pr).fetchall()
    else:
        # gaps first: cells >= 5 km from any mill, then by suitability score
        cells = conn.execute(f"{sel} where suit_class in ('high','medium') and {f} order by (coalesce(d_mill,0) >= 5000) desc, score desc limit 800", fp).fetchall()
    gap_cells = conn.execute(f"select count(*) from analysis.site_suitability where suit_class='high' and coalesce(d_mill,0) >= 5000 and {f}", fp).fetchone()[0]
    chosen = []
    for c in cells:
        if all(math.hypot(c[11] - o[11], c[12] - o[12]) >= 2000 for o in chosen):
            chosen.append(c)
        if len(chosen) >= top:
            break
    cands = []
    for i, c in enumerate(chosen, 1):
        s = conn.execute("""select count(*), coalesce(sum(pop),0), count(*) filter (where nearest_mill_km > 5),
                   coalesce(sum(pop) filter (where nearest_mill_km > 5),0)
                 from analysis.community_mill_access where ST_DWithin(geom, ST_SetSRID(ST_MakePoint(%s,%s),28191), 5000)""", (c[11], c[12])).fetchone()
        dcen = round(math.hypot(c[11] - center["x"], c[12] - center["y"]) / 1000, 1) if center else None
        cands.append({"rank": i, "score": _f(c[1]), "suit": c[2], "d_mill_km": round((c[3] or 0) / 1000, 1),
                      "d_grove_m": round(c[4] or 0), "d_road_m": round(c[5] or 0), "d_comm_m": round(c[6] or 0),
                      "d_spring_m": round(c[7] or 0), "d_stream_m": round(c[8] or 0), "slope_deg": round(c[9] or 0, 1),
                      "elev_m": round(c[10] or 0), "communities_5km": s[0], "pop_5km": int(s[1]),
                      "underserved_5km": s[2], "underserved_pop": int(s[3]), "lon": _f(c[13]), "lat": _f(c[14]),
                      "gov": c[15], "dist_from_place_km": dcen})
    names = [m[1] for m in mills[:8]]
    nearest = []
    if center:
        nearest = [{"name": r[0], "km": round(float(r[1]) / 1000, 1)} for r in conn.execute(
            "select name_ar, ST_Distance(geom, ST_SetSRID(ST_MakePoint(%s,%s),28191)) d from clean.olive_mills order by d limit 3",
            (center["x"], center["y"])).fetchall()]
    if center and sufficient:
        near = min(cands, key=lambda x: x["dist_from_place_km"]) if cands else None
        text = "يوجد %d معصرة ضمن %g كم من %s (%s)%s، فالمنطقة مخدومة بشكل كافٍ." % (
            len(mills), radius_km, center["name"], "، ".join(names), "" if share is None else " وتغطي %d%% من تجمعات النطاق" % share)
        if near:
            text += " أقرب موقع مناسب لمعصرة إضافية على بعد %.1f كم (الدرجة %.0f)." % (near["dist_from_place_km"], near["score"])
        else:
            text += " لم أجد موقعاً مناسباً قريباً حسب التحليل."
    elif center:
        text = "نطاق %s فيه %d معصرة فقط%s، وهناك %d تجمع أبعد من 5 كم عن أقرب معصرة، فالمنطقة تحتاج معصرة." % (
            center["name"], len(mills), (" (%s)" % "، ".join(names)) if names else "", len(under))
        text += " أفضل المواقع المقترحة داخل النطاق معروضة على الخريطة." if cands else " لم أجد موقعاً مناسباً داخل النطاق."
    else:
        text = "في %s %d معصرة في القاعدة، و%d من %d تجمعاً (%s%%) ضمن 5 كم من معصرة. الفجوات: %d تجمع أبعد من 5 كم." % (
            scope, len(mills), served, n_c, share if share is not None else "-", len(under))
        if cands:
            gap_c = [c for c in cands if c["d_mill_km"] >= 5]
            text += " المواقع المقترحة تفضّل مناطق الفجوة؛ %d منها أبعد من 5 كم عن أي معصرة." % len(gap_c)
        if gap_cells:
            text += " يوجد حوالي %g كم² شديدة الملاءمة (الدرجة 80+) على بعد أكثر من 5 كم عن أي معصرة." % (gap_cells * 0.25)
        elif cands:
            text += " لا توجد مناطق شديدة الملاءمة (80+) في الفجوات؛ أعلى درجة بين المقترحات %.0f، أي ملاءمة متوسطة." % max(c["score"] for c in cands)
    if nearest:
        text += " أقرب المعاصر: " + "، ".join("%s (%s كم)" % (n["name"], n["km"]) for n in nearest) + "."
    summary = {"scope": scope, "verdict": "كافية" if sufficient else "فجوة/نقص", "mills_in_area": len(mills),
               "mills": names, "nearest_mills": nearest, "communities": n_c, "served_5km_pct": share, "text": text,
               "underserved_top": [{"name": c[0], "pop": c[1], "km": round(c[2], 1) if c[2] is not None else None} for c in under[:8]],
               "candidates": cands, "gap_high_km2": gap_cells * 0.25, "caveat": CAVEAT}
    return {"center": center, "radius_km": radius_km, "summary": summary,
            "mills": [{"gid": m[0], "name_ar": m[1], "mill_type": m[2], "confidence": m[3], "gov": m[4], "lon": _f(m[5]), "lat": _f(m[6])} for m in mills],
            "underserved": [{"name_ar": c[0], "pop": c[1], "km": round(c[2], 1) if c[2] is not None else None, "lon": _f(c[4]), "lat": _f(c[5])} for c in under[:40]]}


def mills_near(conn, center, radius_km=5.0):
    rows = conn.execute("""select name_ar, gov, mill_type, confidence,
          round((ST_Distance(geom, ST_SetSRID(ST_MakePoint(%s,%s),28191))/1000)::numeric,2)::float,
          ST_X(ST_Transform(geom,4326)), ST_Y(ST_Transform(geom,4326))
        from clean.olive_mills where ST_DWithin(geom, ST_SetSRID(ST_MakePoint(%s,%s),28191), %s)
        order by 5""", (center["x"], center["y"], center["x"], center["y"], radius_km * 1000)).fetchall()
    return [dict(zip(("name_ar", "gov", "mill_type", "confidence", "dist_km", "lon", "lat"), r)) for r in rows]
