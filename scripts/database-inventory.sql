-- Catalog metadata only. No credentials, statement text or individual user data.
\pset pager off
\pset footer off
\pset format unaligned
BEGIN READ ONLY;
SELECT now(),current_database(),current_setting('server_version'),version_num FROM alembic_version;
SELECT datname,pg_get_userbyid(datdba) AS owner,datacl FROM pg_database WHERE datname=current_database();
SELECT nspname,pg_get_userbyid(nspowner) AS owner,nspacl FROM pg_namespace
 WHERE nspname NOT LIKE 'pg_toast%' AND nspname NOT LIKE 'pg_temp%' ORDER BY 1;
SELECT rolname,rolcanlogin,rolsuper,rolbypassrls,rolcreaterole,rolcreatedb,rolreplication,
 ARRAY(SELECT pg_get_userbyid(roleid) FROM pg_auth_members WHERE member=r.oid) AS memberships
 FROM pg_roles r WHERE rolcanlogin OR rolname NOT LIKE 'pg_%' ORDER BY 1;
SELECT relname,pg_get_userbyid(relowner),relrowsecurity,relforcerowsecurity,relacl
 FROM pg_class WHERE relnamespace='public'::regnamespace AND relkind='r' ORDER BY 1;
SELECT grantee,table_name,privilege_type,string_agg(column_name,', ' ORDER BY column_name) AS columns
 FROM information_schema.column_privileges WHERE table_schema='public' AND grantee<>'forge_owner'
 GROUP BY 1,2,3 ORDER BY 1,2,3;
SELECT tablename,policyname,roles,cmd,qual,with_check FROM pg_policies WHERE schemaname='public' ORDER BY 1;
SELECT oid::regprocedure,pg_get_userbyid(proowner),prosecdef,proconfig,proacl
 FROM pg_proc WHERE pronamespace='public'::regnamespace ORDER BY 1;
SELECT pg_get_userbyid(defaclrole),defaclobjtype,defaclacl FROM pg_default_acl;
SELECT conrelid::regclass,conname,convalidated,pg_get_constraintdef(oid) FROM pg_constraint
 WHERE connamespace='public'::regnamespace ORDER BY 1,2;
SELECT indexdef FROM pg_indexes WHERE schemaname='public' ORDER BY indexname;
SELECT usename,state,count(*) FROM pg_stat_activity WHERE datname=current_database() GROUP BY 1,2 ORDER BY 1,2;
COMMIT;
