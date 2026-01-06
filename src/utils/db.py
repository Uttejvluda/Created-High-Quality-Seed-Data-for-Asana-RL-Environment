from pathlib import Path
from typing import Iterable

from sqlalchemy.engine import Engine


def execute_schema(engine: Engine, schema_path: Path) -> None:
    sql = schema_path.read_text(encoding="utf-8")
    with engine.begin() as conn:
        for statement in _split_sql_statements(sql):
            if statement.strip():
                conn.exec_driver_sql(statement)


def _split_sql_statements(sql: str) -> Iterable[str]:
    # Very simple splitter on ';' – schema.sql is static and controlled.
    buff: list[str] = []
    for line in sql.splitlines():
        buff.append(line)
        if ";" in line:
            yield "\n".join(buff)
            buff = []
    if buff:
        yield "\n".join(buff)


