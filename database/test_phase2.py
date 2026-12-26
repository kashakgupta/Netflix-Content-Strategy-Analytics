"""Run from project root. Use --prepare-reader only to stage the Windows login."""
import os
from pathlib import Path
import secrets
import subprocess
import sys

import psycopg2.extensions
from test_phase1 import ROOT, SQL, run

sys.path.insert(0, str(ROOT))
from src.database import TARGET, get_engine, local_password, read_query


def check(replica, port):
    prepare = "--prepare-reader" in sys.argv
    password = (local_password() if prepare else None) or secrets.token_urlsafe(36)
    verifier = psycopg2.extensions.encrypt_password(password, "netflix_reader", replica,
                                                    algorithm="scram-sha-256")
    sql = (SQL / "reader.sql.in").read_text(encoding="utf8").replace("__VERIFIER__", verifier)
    replica.commit()
    with replica.cursor() as cursor:
        cursor.execute(sql)
        assert cursor.fetchone() == ("netflix_db", True, True)
    settings = dict(DB_HOST="127.0.0.1", DB_PORT=str(port), DB_USER="netflix_reader",
                    DB_PASSWORD=password, DB_NAME="netflix_db", NETFLIX_REPLICA="1")
    os.environ.update(settings)
    engine = get_engine()
    assert read_query(engine, "SELECT :value AS value", {"value": 12}).iloc[0, 0] == 12
    assert not read_query(engine, """SELECT has_table_privilege(current_user,
        'public.netflix_titles', 'UPDATE') AS can_write""").iloc[0, 0]
    engine.dispose()
    os.environ["DB_PORT"] = "0"
    try:
        get_engine()
    except ValueError as exc:
        assert password not in str(exc)
    else:
        raise AssertionError("Expected invalid port rejection")
    os.environ.update(settings)
    out = ROOT / "results/tables/phase2_replica"
    out.mkdir(exist_ok=True, parents=True)
    subprocess.run([sys.executable, "-m", "nbconvert", "--execute", "--to", "notebook",
                    "--ExecutePreprocessor.kernel_name=netflix-strategy",
                    "--ExecutePreprocessor.timeout=120", "--output-dir", str(out),
                    "notebooks/01_Data_Understanding.ipynb"], cwd=ROOT, check=True)
    print("Replica notebook, bound parameter, invalid port and write privilege checks passed.")
    if prepare:
        import win32cred
        folder = Path(os.environ["LOCALAPPDATA"]) / "NetflixContentStrategy"
        folder.mkdir(exist_ok=True)
        path = folder / "create_reader.sql"
        if path.exists():
            raise FileExistsError("Existing local setup script preserved.")
        if local_password() is None:
            win32cred.CredWrite(dict(Type=win32cred.CRED_TYPE_GENERIC, TargetName=TARGET,
                UserName="netflix_reader", CredentialBlob=password,
                Persist=win32cred.CRED_PERSIST_LOCAL_MACHINE))
        assert local_password() == password
        with path.open("x", encoding="utf8") as f:
            f.write(sql)
        print("Local reader setup ready:", path)


if __name__ == "__main__":
    run(check)
