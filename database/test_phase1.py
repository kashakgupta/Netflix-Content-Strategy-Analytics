"""Test the SQL in a disposable local PostgreSQL cluster, never the user's server."""
import csv
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import tempfile

import psycopg2

ROOT = Path(__file__).resolve().parents[1]
BIN = Path(os.environ.get("PG_BIN", r"C:\Program Files\PostgreSQL\18\bin"))
SQL = ROOT / "database"
OUT = ROOT / "results/tables/phase1_reference"


def check_reports(conn):
    with (ROOT / "data/raw/netflix_titles.csv").open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        next(reader)
        source = {r[0]: r for r in reader}
        n = len(source)
    OUT.mkdir(parents=True, exist_ok=True)
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM public.netflix_titles")
        rows = cur.fetchall()
        assert len(rows) == n
        for row in rows:
            assert source[row[0]] == [str(x) if x is not None else "" for x in row], row[0]
        print("All fields match CSV for", n, "titles")
        queries = {"validation": (SQL / "data_validation.sql").read_text(encoding="utf8")}
        parts = re.split(r"^-- report: (\w+)\n", (SQL / "business_queries.sql").read_text(encoding="utf8"), flags=re.M)
        queries.update(zip(parts[1::2], parts[2::2]))
        for name, query in queries.items():
            cur.execute(query)
            records = cur.fetchall()
            assert records, name
            if name == "overview":
                assert records[0][0] == n == sum(records[0][1:3])
            if name == "annual":
                assert sum(r[1] for r in records) == sum(bool(r[6].strip()) for r in source.values())
            if name in ("genres", "countries"):
                from collections import Counter
                col = 10 if name == "genres" else 5
                counts = Counter(label for r in source.values() for label in
                                 {v.strip() for v in r[col].split(",")} if label)
                assert counts == {r[0]: r[1] for r in records}
            print(name, len(records))
            with (OUT / (name + ".csv")).open("w", newline="", encoding="utf8") as f:
                writer = csv.writer(f)
                writer.writerow([d.name for d in cur.description])
                writer.writerows(records)


def check_existing(conn):
    from psycopg2.extras import execute_values
    fields = "show_id type title director casts country date_added release_year rating duration listed_in description".split()
    with (ROOT / "results/tables/existing_titles.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = [json.loads(r["record"]) for r in csv.DictReader(f)]
    with conn.cursor() as cur:
        cur.execute("CREATE TABLE public.netflix_titles (" + ",".join(
            name + (" integer" if name == "release_year" else " text") for name in fields) + ")")
        execute_values(cur, "INSERT INTO public.netflix_titles VALUES %s",
                       [tuple(r[k] for k in fields) for r in rows])
        conn.commit()
        cur.execute((SQL / "install_existing.sql").read_text(encoding="utf8"))
        print("Export replica:", cur.fetchone())
        cur.execute("SELECT to_jsonb(t) FROM public.netflix_titles t")
        assert {r[0]["show_id"]:r[0] for r in cur} == {r["show_id"]:r for r in rows}
        cur.execute("SELECT * FROM netflix_bi.source_titles")
        corrected = {r[0]: [str(x) if x is not None else "" for x in r] for r in cur}
        with (ROOT / "data/raw/netflix_titles.csv").open(encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f)
            next(reader)
            assert corrected == {r[0]: r for r in reader}
        print("Export unchanged. Corrected view matches all CSV fields.")


def run(phase2=None):
    with tempfile.TemporaryDirectory(prefix="netflix_sql_") as tmp:
        data = Path(tmp) / "cluster"
        password = secrets.token_urlsafe(32)
        pwfile = Path(tmp) / "init.txt"
        pwfile.write_text(password + "\n", encoding="ascii")
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        assert port != 5432
        def command(program, *args):
            subprocess.run([str(BIN / (program + ".exe")), *args], cwd=ROOT, check=True,
                           env={**os.environ, "PGPASSWORD": password, "PGCLIENTENCODING": "UTF8"})
        command("initdb", "-D", data, "-U", "phase1_test", "-A", "scram-sha-256",
                "--pwfile", pwfile, "-E", "UTF8", "--locale=C")
        pwfile.unlink()
        ctl = ["-D", data, "-w"]
        command("pg_ctl", *ctl, "-l", Path(tmp) / "server.log", "-o",
                f"-h 127.0.0.1 -p {port} -c shared_buffers=32MB -c max_connections=10", "start")
        try:
            def script(name):
                command("psql", "-X", "-w", "-v", "ON_ERROR_STOP=1", "-h", "127.0.0.1",
                        "-p", str(port), "-U", "phase1_test", "-d", "postgres", "-f", SQL / name)
            if phase2 is not None:
                command("createdb", "-h", "127.0.0.1", "-p", str(port), "-U", "phase1_test", "netflix_db")
                replica = psycopg2.connect(host="127.0.0.1", port=port, user="phase1_test",
                                           password=password, dbname="netflix_db")
                try:
                    check_existing(replica)
                    phase2(replica, port)
                finally:
                    replica.close()
                return
            for file in ("schema.sql", "import_data.sql", "import_data.sql", "views.sql"):
                script(file)
            conn = psycopg2.connect(host="127.0.0.1", port=port, user="phase1_test",
                                    password=password, dbname="postgres")
            try:
                check_reports(conn)
            finally:
                conn.close()
            if (ROOT / "results/tables/existing_titles.csv").exists():
                from prepare_existing import build
                build()
                command("createdb", "-h", "127.0.0.1", "-p", str(port), "-U", "phase1_test", "replica")
                replica = psycopg2.connect(host="127.0.0.1", port=port, user="phase1_test",
                                           password=password, dbname="replica")
                try:
                    check_existing(replica)
                finally:
                    replica.close()
        finally:
            command("pg_ctl", *ctl, "-m", "fast", "stop")


if __name__ == "__main__":
    run()
