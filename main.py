import mimetypes
import os
import re
import secrets
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Annotated, Any, Literal

import psycopg
from cereal_images import find_product_image
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from fastapi.responses import FileResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from psycopg.rows import dict_row

load_dotenv()

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "cereal_api")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD")

if not DB_PASSWORD:
    raise RuntimeError(
        "DB_PASSWORD is not set. Copy .env.example to .env and configure it."
    )

API_USERNAME = os.getenv("API_USERNAME")
API_PASSWORD = os.getenv("API_PASSWORD")

app = FastAPI(title="Cereal API", version="1.0.0")
FRONTEND_DIR = Path(__file__).parent / "frontend"


class CerealData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=100)
    mfr: str = Field(min_length=1, max_length=1)
    type: Literal["C", "H"]
    calories: int | None
    protein: int | None
    fat: int | None
    sodium: int | None
    fiber: float | None
    carbo: float | None
    sugars: int | None
    potassium: int | None
    vitamins: int | None
    shelf: int | None
    weight: float | None
    cups: float | None
    rating: float | None


class Cereal(CerealData):
    id: int


class CerealInput(CerealData):
    id: int | None = None


FilterField = Literal[
    "id",
    "name",
    "mfr",
    "type",
    "calories",
    "protein",
    "fat",
    "sodium",
    "fiber",
    "carbo",
    "sugars",
    "potassium",
    "vitamins",
    "shelf",
    "weight",
    "cups",
    "rating",
]

FILTER_FIELDS: dict[str, type] = {
    "id": int,
    "name": str,
    "mfr": str,
    "type": str,
    "calories": int,
    "protein": int,
    "fat": int,
    "sodium": int,
    "fiber": Decimal,
    "carbo": Decimal,
    "sugars": int,
    "potassium": int,
    "vitamins": int,
    "shelf": int,
    "weight": Decimal,
    "cups": Decimal,
    "rating": Decimal,
}

INTEGER_FILTER_FIELDS = {
    field for field, value_type in FILTER_FIELDS.items() if value_type is int
}
NUMERIC_FILTER_FIELDS = {
    field for field, value_type in FILTER_FIELDS.items() if value_type is not str
}
FILTER_OPERATORS = {
    "=": "=",
    "!=": "<>",
    ">": ">",
    ">=": ">=",
    "<": "<",
    "<=": "<=",
}
FILTER_EXPRESSION = re.compile(
    r"^(?P<field>[a-z_]+)\s*(?P<operator>>=|<=|!=|=|>|<)\s*(?P<value>.+)$"
)

basic_auth = HTTPBasic()


def connect_to_database() -> psycopg.Connection[Any]:
    return psycopg.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        row_factory=dict_row,
    )


def require_api_credentials(
    credentials: Annotated[HTTPBasicCredentials, Depends(basic_auth)],
) -> None:
    if not API_USERNAME or not API_PASSWORD:
        raise HTTPException(
            status_code=503,
            detail="Set API_USERNAME and API_PASSWORD in .env to enable write operations.",
        )

    username_matches = secrets.compare_digest(
        credentials.username.encode("utf-8"),
        API_USERNAME.encode("utf-8"),
    )
    password_matches = secrets.compare_digest(
        credentials.password.encode("utf-8"),
        API_PASSWORD.encode("utf-8"),
    )
    if not (username_matches and password_matches):
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password.",
            headers={"WWW-Authenticate": "Basic"},
        )


def normalize_cereal_type(value: str) -> str:
    normalized = value.strip().casefold()
    if normalized in {"c", "cold"}:
        return "C"
    if normalized in {"h", "hot"}:
        return "H"
    raise HTTPException(
        status_code=422,
        detail="type must be C, H, cold, or hot.",
    )


def parse_filter(expression: str) -> tuple[str, str, Any]:
    match = FILTER_EXPRESSION.fullmatch(expression.strip())
    if match is None:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid filter '{expression}'. Use a field, operator, and value.",
        )

    field = match.group("field")
    operator = match.group("operator")
    raw_value = match.group("value").strip()

    if field not in FILTER_FIELDS:
        raise HTTPException(
            status_code=422,
            detail=f"Filtering by '{field}' is not supported.",
        )
    if operator not in {"=", "!="} and field not in NUMERIC_FILTER_FIELDS:
        raise HTTPException(
            status_code=422,
            detail=f"Operator '{operator}' can only be used with numeric fields.",
        )

    try:
        if field in INTEGER_FILTER_FIELDS:
            value: Any = int(raw_value)
        elif field in NUMERIC_FILTER_FIELDS:
            value = Decimal(raw_value)
            if not value.is_finite():
                raise ValueError
        elif field == "type":
            value = normalize_cereal_type(raw_value)
        elif field == "mfr":
            value = raw_value.upper()
        else:
            value = raw_value
    except (InvalidOperation, ValueError) as error:
        raise HTTPException(
            status_code=422,
            detail=f"'{raw_value}' is not a valid value for '{field}'.",
        ) from error

    return field, FILTER_OPERATORS[operator], value


@app.get("/", response_class=FileResponse, include_in_schema=False)
def root() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    try:
        with connect_to_database() as connection:
            connection.execute("SELECT 1")
    except psycopg.OperationalError as error:
        raise HTTPException(
            status_code=503,
            detail="Could not connect to the PostgreSQL database.",
        ) from error

    return {"status": "ok", "database": "connected"}


@app.get(
    "/cereals",
    response_model=list[Cereal],
    description=(
        "Filter by mfr, type (C/H or cold/hot), and fat. "
        "Repeat the filter parameter for other fields, e.g. "
        "`filter=calories>=100&filter=sugars!=0`. "
        "Supported operators: =, !=, >, >=, <, <=."
    ),
)
def list_cereals(
    mfr: str | None = Query(default=None, description="Exact manufacturer code."),
    cereal_type: str | None = Query(
        default=None,
        alias="type",
        description="C, H, cold, or hot.",
    ),
    fat: int | None = Query(default=None, description="Exact fat value in grams."),
    filters: list[str] | None = Query(
        default=None,
        alias="filter",
        description="Repeat for additional field comparisons, e.g. calories>=100.",
    ),
    sort_by: FilterField | None = Query(
        default=None,
        description="Field to sort by.",
    ),
    sort_order: Literal["asc", "desc"] = Query(
        default="asc",
        description="Sort direction.",
    ),
) -> list[dict[str, Any]]:
    conditions: list[str] = []
    values: list[Any] = []

    if mfr is not None:
        conditions.append("mfr = %s")
        values.append(mfr.strip().upper())
    if cereal_type is not None:
        conditions.append("type = %s")
        values.append(normalize_cereal_type(cereal_type))
    if fat is not None:
        conditions.append("fat = %s")
        values.append(fat)

    for expression in filters or []:
        field, operator, value = parse_filter(expression)
        conditions.append(f"{field} {operator} %s")
        values.append(value)

    query = "SELECT * FROM cereal"
    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    order_column = sort_by or "id"
    order_direction = sort_order.upper()
    query += f" ORDER BY {order_column} {order_direction}"
    if order_column != "id":
        query += ", id ASC"

    with connect_to_database() as connection:
        rows = connection.execute(query, values).fetchall()
    return rows


@app.get("/cereals/{cereal_id}", response_model=Cereal)
def get_cereal(cereal_id: int) -> dict[str, Any]:
    with connect_to_database() as connection:
        cereal = connection.execute(
            "SELECT * FROM cereal WHERE id = %s",
            (cereal_id,),
        ).fetchone()

    if cereal is None:
        raise HTTPException(status_code=404, detail="Cereal not found.")

    return cereal


@app.get(
    "/cereals/{cereal_id}/image",
    response_model=None,
    response_class=FileResponse,
    responses={
        200: {
            "description": "Image of the requested cereal.",
            "content": {
                "image/jpeg": {"schema": {"type": "string", "format": "binary"}},
                "image/png": {"schema": {"type": "string", "format": "binary"}},
            },
        },
        404: {"description": "Cereal or image not found."},
    },
)
def get_cereal_image(cereal_id: int) -> FileResponse:
    with connect_to_database() as connection:
        cereal = connection.execute(
            "SELECT name FROM cereal WHERE id = %s",
            (cereal_id,),
        ).fetchone()

    if cereal is None:
        raise HTTPException(status_code=404, detail="Cereal not found.")

    image_path = find_product_image(cereal["name"])
    print(f"Image path for cereal '{cereal['name']}': {image_path}")
    if image_path is None:
        raise HTTPException(status_code=404, detail="Image not found.")

    media_type, _ = mimetypes.guess_type(image_path.name)
    if media_type is None:
        raise RuntimeError(f"Could not determine image type for '{image_path.name}'.")

    return FileResponse(image_path, media_type=media_type)


@app.get("/cereals/by-name/{name}", response_model=Cereal)
def get_cereal_by_name(name: str) -> dict[str, Any]:
    with connect_to_database() as connection:
        cereal = connection.execute(
            "SELECT * FROM cereal WHERE name = %s",
            (name,),
        ).fetchone()

    if cereal is None:
        raise HTTPException(status_code=404, detail="Cereal not found.")

    return cereal


@app.post("/cereals", response_model=Cereal)
def create_or_update_cereal(
    cereal: CerealInput,
    response: Response,
    _: Annotated[None, Depends(require_api_credentials)],
) -> dict[str, Any]:
    values = cereal.model_dump(exclude={"id"})
    columns = tuple(values)
    column_list = ", ".join(columns)
    placeholders = ", ".join("%s" for _ in columns)

    try:
        with connect_to_database() as connection:
            if cereal.id is not None:
                assignments = ", ".join(f"{column} = %s" for column in columns)
                parameters = tuple(values[column] for column in columns) + (cereal.id,)
                saved_cereal = connection.execute(
                    f"UPDATE cereal SET {assignments} WHERE id = %s RETURNING *",
                    parameters,
                ).fetchone()
                if saved_cereal is None:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            "That ID does not exist. Omit the id to create a new "
                            "cereal; IDs are generated by the database."
                        ),
                    )
            else:
                saved_cereal = connection.execute(
                    f"INSERT INTO cereal ({column_list}) "
                    f"VALUES ({placeholders}) RETURNING *",
                    tuple(values[column] for column in columns),
                ).fetchone()
                response.status_code = status.HTTP_201_CREATED
    except psycopg.errors.UniqueViolation as error:
        raise HTTPException(
            status_code=409,
            detail="A cereal with that name already exists.",
        ) from error

    return saved_cereal


@app.delete(
    "/cereals/{cereal_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def delete_cereal(
    cereal_id: int,
    _: Annotated[None, Depends(require_api_credentials)],
) -> Response:
    with connect_to_database() as connection:
        deleted_cereal = connection.execute(
            "DELETE FROM cereal WHERE id = %s RETURNING id",
            (cereal_id,),
        ).fetchone()

    if deleted_cereal is None:
        raise HTTPException(status_code=404, detail="Cereal not found.")

    return Response(status_code=status.HTTP_204_NO_CONTENT)


app.mount(
    "/frontend",
    StaticFiles(directory=FRONTEND_DIR),
    name="frontend",
)
