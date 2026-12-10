"""Publishes the olive_gis layers to GeoServer and applies the SLD styles in geoserver/styles/.
Run:  python geoserver/apply_styles.py
Asks for the GeoServer admin password in the terminal (never stored). The database
password is read from mcp_server/.env (read-only role olive_ro)."""
import base64, getpass, json, pathlib, urllib.request, urllib.error

GS = "http://localhost:8080/geoserver/rest"
WS, STORE = "olive", "olive_gis"
ROOT = pathlib.Path(__file__).resolve().parent.parent
ENV = dict(l.split("=", 1) for l in (ROOT / "mcp_server" / ".env").read_text(encoding="utf8").splitlines() if "=" in l)
LAYERS = {  # table in schema clean/analysis -> style file
    "clean.olive_mills": "olive_mills", "clean.communities": "communities", "clean.olive_groves": "olive_groves",
    "clean.osm_protected_areas": "osm_protected_areas", "clean.osm_springs": "osm_springs", "clean.osm_waterways": "osm_waterways",
    "analysis.site_suitability": "site_suitability", "analysis.mill_service_area": "mill_service_area",
}
user = input("GeoServer user [admin]: ").strip() or "admin"
auth = "Basic " + base64.b64encode(f"{user}:{getpass.getpass('GeoServer password: ')}".encode()).decode()

def call(method, path, body=None, ctype="application/json", ok=(200, 201)):
    data = body.encode("utf8") if isinstance(body, str) else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(GS + path, data=data, method=method, headers={"Authorization": auth, "Content-Type": ctype, "Accept": "application/json"})
    try:
        return urllib.request.urlopen(req, timeout=60).status
    except urllib.error.HTTPError as e:
        if e.code in (401, 403): raise SystemExit("GeoServer rejected the password.")
        return e.code

call("POST", "/workspaces", {"workspace": {"name": WS}})
for schema in ("clean", "analysis"):
    print("datastore", schema, call("POST", f"/workspaces/{WS}/datastores", {"dataStore": {"name": f"{STORE}_{schema}", "connectionParameters": {"entry": [
        {"@key": "host", "$": ENV["PGHOST"]}, {"@key": "port", "$": ENV["PGPORT"]}, {"@key": "database", "$": ENV["PGDATABASE"]},
        {"@key": "user", "$": ENV["PGUSER"]}, {"@key": "passwd", "$": ENV["PGPASSWORD"]}, {"@key": "dbtype", "$": "postgis"},
        {"@key": "schema", "$": schema}, {"@key": "Expose primary keys", "$": "true"}]}}}))
for table, style in LAYERS.items():
    schema, name = table.split(".")
    sld = (ROOT / "geoserver" / "styles" / f"{style}.sld").read_text(encoding="utf8")
    s1 = call("POST", f"/workspaces/{WS}/styles?name={style}", sld, "application/vnd.ogc.sld+xml")
    if s1 in (403, 500): s1 = call("PUT", f"/workspaces/{WS}/styles/{style}", sld, "application/vnd.ogc.sld+xml")
    s2 = call("POST", f"/workspaces/{WS}/datastores/{STORE}_{schema}/featuretypes", {"featureType": {"name": name, "nativeName": name, "srs": "EPSG:4326", "enabled": True}})
    s3 = call("PUT", f"/layers/{WS}:{name}", {"layer": {"defaultStyle": {"name": f"{WS}:{style}"}}})
    print(f"{name}: style={s1} layer={s2} apply={s3}")
print("Done. Check: http://localhost:8080/geoserver/olive/wms?service=WMS&request=GetCapabilities")
