\getenv worker WORKER_PASSWORD
\getenv dispatcher DISPATCH_PASSWORD
SELECT NOT EXISTS (SELECT FROM pg_roles WHERE rolname='forge_worker') AS newworker,
       NOT EXISTS (SELECT FROM pg_roles WHERE rolname='forge_dispatch') AS newdispatcher \gset
\if :newworker
CREATE ROLE forge_worker LOGIN NOSUPERUSER NOBYPASSRLS PASSWORD :'worker';
\endif
\if :newdispatcher
CREATE ROLE forge_dispatch LOGIN NOSUPERUSER NOBYPASSRLS PASSWORD :'dispatcher';
\endif
GRANT CONNECT ON DATABASE :"DBNAME" TO forge_worker, forge_dispatch;
GRANT USAGE ON SCHEMA public TO forge_worker, forge_dispatch;
\getenv monitor MONITOR_PASSWORD
SELECT NOT EXISTS (SELECT FROM pg_roles WHERE rolname='forge_monitor') AS newmonitor \gset
\if :newmonitor
CREATE ROLE forge_monitor LOGIN NOSUPERUSER NOBYPASSRLS PASSWORD :'monitor';
\endif
GRANT CONNECT ON DATABASE :"DBNAME" TO forge_monitor;
GRANT USAGE ON SCHEMA public TO forge_monitor;
