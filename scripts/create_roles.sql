-- run with: psql -v ro_pw=... -v rw_pw=... -f create_roles.sql   (connected to olive_gis as postgres)
CREATE ROLE olive_ro LOGIN PASSWORD :'ro_pw';
ALTER ROLE olive_ro SET default_transaction_read_only = on;
ALTER ROLE olive_ro SET statement_timeout = '15s';
GRANT CONNECT ON DATABASE olive_gis TO olive_ro;
GRANT USAGE ON SCHEMA public, clean, analysis, rag TO olive_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA public, clean, analysis, rag TO olive_ro;

CREATE ROLE olive_rag_w LOGIN PASSWORD :'rw_pw';
GRANT CONNECT ON DATABASE olive_gis TO olive_rag_w;
GRANT USAGE ON SCHEMA public, rag TO olive_rag_w;
GRANT ALL ON ALL TABLES IN SCHEMA rag TO olive_rag_w;
GRANT ALL ON ALL SEQUENCES IN SCHEMA rag TO olive_rag_w;
