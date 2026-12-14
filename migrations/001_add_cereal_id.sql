BEGIN;

ALTER TABLE public.cereal
    ADD COLUMN id INTEGER GENERATED ALWAYS AS IDENTITY;

ALTER TABLE public.cereal
    DROP CONSTRAINT cereal_pkey;

ALTER TABLE public.cereal
    ADD CONSTRAINT cereal_pkey PRIMARY KEY (id);

ALTER TABLE public.cereal
    ADD CONSTRAINT cereal_name_key UNIQUE (name);

COMMIT;
