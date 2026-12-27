"""Update stored UDA membership numbers in the configured master register."""

import os

import psycopg


BATCH_SIZE = 5000
EXPECTED_DATABASE = "odm_voter_verification"

BATCH_SQL = """
WITH batch AS MATERIALIZED (
    SELECT national_id
    FROM public.master_voters
    WHERE national_id > %s
      AND national_id ~ '^[0-9]{7,8}$'
      AND party_membership_number IS DISTINCT FROM ('UDA' || national_id)
    ORDER BY national_id
    LIMIT %s
), updated AS (
    UPDATE public.master_voters AS voter
    SET party_membership_number = 'UDA' || voter.national_id
    FROM batch
    WHERE voter.national_id = batch.national_id
      AND voter.party_membership_number IS DISTINCT FROM ('UDA' || voter.national_id)
    RETURNING voter.national_id
)
SELECT (SELECT max(national_id) FROM batch), count(*) FROM updated
"""

REMAINING_SQL = """
SELECT count(*)
FROM public.master_voters
WHERE national_id ~ '^[0-9]{7,8}$'
  AND party_membership_number IS DISTINCT FROM ('UDA' || national_id)
"""


def main():
    url = os.environ.get("MASTER_REGISTER_DATABASE_URL", "").strip()
    if not url:
        raise SystemExit("MASTER_REGISTER_DATABASE_URL is missing. No changes made.")

    with psycopg.connect(url, connect_timeout=10, options="-c lock_timeout=5000") as conn:
        database = conn.info.dbname
        host = conn.info.host
        print(f"Connected database: {database} | Host: {host}", flush=True)
        expected = input("Paste the internal Hostname from uda-master-voter-register in Render: ").strip()
        if not expected or host.split(".")[0].lower() != expected.split(".")[0].lower():
            raise SystemExit("Hostname does not match. No changes made.")
        if database != EXPECTED_DATABASE:
            raise SystemExit("Database name does not match. No changes made.")

        register_matches = conn.execute("""
            SELECT to_regclass('public.uda_voter_serials') IS NOT NULL
               AND EXISTS (
                   SELECT 1 FROM pg_trigger
                   WHERE tgrelid = to_regclass('public.master_voters')
                     AND tgname = 'assign_uda_voter_serial'
                     AND NOT tgisinternal
               )
        """).fetchone()[0]
        if not register_matches:
            raise SystemExit("UDA serial table or trigger is missing. No changes made.")
        conn.commit()

        last_id, total, next_report = "", 0, 100000
        while True:
            end_id, changed = conn.execute(BATCH_SQL, (last_id, BATCH_SIZE)).fetchone()
            conn.commit()
            if end_id is None:
                break
            last_id = end_id
            total += changed
            if total >= next_report:
                print(f"Updated {total:,} membership numbers", flush=True)
                next_report = total + 100000

        remaining = conn.execute(REMAINING_SQL).fetchone()[0]
        print(f"Updated: {total:,} | Remaining: {remaining:,}", flush=True)
        if remaining:
            raise SystemExit("Run again to process remaining rows.")


if __name__ == "__main__":
    main()
