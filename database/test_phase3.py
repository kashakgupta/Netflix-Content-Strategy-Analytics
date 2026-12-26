"""Check the full SQL load only on the disposable export replica."""
import csv
from test_phase1 import ROOT, SQL, run


def check(replica, port):
    script = (SQL / "load_cleaned.sql").read_text(encoding="utf8")
    replica.commit()
    with replica.cursor() as cur:
        for i in range(2):
            cur.execute(script)
            print("Load", i + 1, cur.fetchone())
        for name in ("cleaned", "genres", "countries", "cast", "directors"):
            table = "netflix_cleaned" if name == "cleaned" else "title_" + name
            cur.execute("SELECT * FROM netflix_clean." + table)
            fields = [c.name for c in cur.description]
            actual = sorted(tuple("" if v is None else str(v) for v in row) for row in cur)
            with (ROOT / "data/processed" / f"netflix_{name}.csv").open(encoding="utf8", newline="") as f:
                reader = csv.reader(f)
                assert fields == next(reader)
                expected = sorted(tuple(r) for r in reader)
            assert len(expected) == len(actual), (name, len(expected), len(actual))
            for a, b in zip(expected, actual):
                if a != b:
                    raise AssertionError((name, a[0], [(k, ascii(x), ascii(y)) for k,x,y in zip(fields,a,b) if x != y][:2]))
            print(name, len(actual), "all fields matched")
        cur.execute("""SELECT contype,count(*) FROM pg_constraint
                       WHERE connamespace='netflix_clean'::regnamespace GROUP BY contype""")
        counts = dict(cur.fetchall())
        assert counts["p"] == 5 and counts["f"] == 4
        print("Primary and foreign keys verified")
        cur.execute("UPDATE netflix_clean.netflix_cleaned SET title='test change' WHERE show_id='s1'")
        try:
            cur.execute(script)
        except Exception as exc:
            replica.rollback()
            assert 'Existing cleaned records differ' in str(exc), str(exc)
        else:
            raise AssertionError("Expected rejection on drift")
        print("Changed data rejected")


if __name__ == "__main__":
    run(check)
