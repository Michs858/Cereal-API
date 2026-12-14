CREATE TABLE cereal (
    name       VARCHAR(100) PRIMARY KEY,
    mfr        CHAR(1) NOT NULL,
    type       CHAR(1) NOT NULL,
    calories   SMALLINT,
    protein    SMALLINT,
    fat        SMALLINT,
    sodium     SMALLINT,
    fiber      NUMERIC(4, 1),
    carbo      NUMERIC(4, 1),
    sugars     SMALLINT,
    potassium  SMALLINT,
    vitamins   SMALLINT,
    shelf      SMALLINT,
    weight     NUMERIC(5, 2),
    cups       NUMERIC(4, 2),
    rating     NUMERIC(10, 6)
);