BEGIN;

-- Keep the UDA serial prefix reserved in the existing master register.
DO $migration$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'public.master_voters'::regclass
          AND conname = 'master_voters_reserve_uda_serial_prefix'
    ) THEN
        ALTER TABLE public.master_voters
            ADD CONSTRAINT master_voters_reserve_uda_serial_prefix
            CHECK (lower(btrim(serial_no)) NOT LIKE 'uda-v-%');
    END IF;
END;
$migration$;

CREATE TABLE IF NOT EXISTS public.uda_voter_serials (
    national_id text PRIMARY KEY,
    serial_number bigint GENERATED ALWAYS AS IDENTITY UNIQUE,
    uda_serial text GENERATED ALWAYS AS (
        'UDA-V-' || lpad(serial_number::text, 10, '0')
    ) STORED UNIQUE,
    CHECK (serial_number BETWEEN 1 AND 9999999999)
);

CREATE OR REPLACE FUNCTION public.assign_uda_voter_serial()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $function$
BEGIN
    INSERT INTO public.uda_voter_serials (national_id)
    VALUES (NEW.national_id)
    ON CONFLICT (national_id) DO NOTHING;
    RETURN NEW;
END;
$function$;

DROP TRIGGER IF EXISTS assign_uda_voter_serial ON public.master_voters;
CREATE TRIGGER assign_uda_voter_serial
AFTER INSERT OR UPDATE OF national_id ON public.master_voters
FOR EACH ROW EXECUTE FUNCTION public.assign_uda_voter_serial();

INSERT INTO public.uda_voter_serials (national_id)
SELECT voter.national_id
FROM public.master_voters AS voter
WHERE NOT EXISTS (
    SELECT 1 FROM public.uda_voter_serials AS existing
    WHERE existing.national_id = voter.national_id
)
ORDER BY voter.national_id
ON CONFLICT (national_id) DO NOTHING;

COMMIT;

-- Report coverage without returning personal data.
SELECT count(*) AS active_master_voters,
       count(serial.uda_serial) AS active_voters_with_uda_serial
FROM public.master_voters AS voter
LEFT JOIN public.uda_voter_serials AS serial USING (national_id)
WHERE voter.active;
