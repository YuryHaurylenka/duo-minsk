from pathlib import Path
import re


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DOLLAR_QUOTE = re.compile(r"\$([A-Za-z_][A-Za-z0-9_]*)?\$")


def validate_dollar_quotes(sql: str, source: str) -> None:
    index = 0
    state = "normal"

    while index < len(sql):
        char = sql[index]
        next_char = sql[index + 1] if index + 1 < len(sql) else ""

        if state == "line_comment":
            if char == "\n":
                state = "normal"
            index += 1
            continue

        if state == "block_comment":
            if char == "*" and next_char == "/":
                state = "normal"
                index += 2
            else:
                index += 1
            continue

        if state == "single_quote":
            if char == "'" and next_char == "'":
                index += 2
            elif char == "'":
                state = "normal"
                index += 1
            else:
                index += 1
            continue

        if char == "-" and next_char == "-":
            state = "line_comment"
            index += 2
            continue

        if char == "/" and next_char == "*":
            state = "block_comment"
            index += 2
            continue

        if char == "'":
            state = "single_quote"
            index += 1
            continue

        if char == "$":
            match = DOLLAR_QUOTE.match(sql, index)
            if not match:
                raise AssertionError(f"{source}: invalid or bare dollar quote at offset {index}")
            delimiter = match.group(0)
            closing_index = sql.find(delimiter, match.end())
            if closing_index < 0:
                raise AssertionError(f"{source}: unclosed dollar-quote delimiter {delimiter}")
            index = closing_index + len(delimiter)
            continue

        index += 1


def test_all_supabase_sql_files_have_balanced_dollar_quote_delimiters():
    sql_files = sorted((REPOSITORY_ROOT / "supabase").rglob("*.sql"))
    assert sql_files, "No Supabase SQL files were found"

    for path in sql_files:
        validate_dollar_quotes(path.read_text(), str(path.relative_to(REPOSITORY_ROOT)))


def test_validator_rejects_bare_dollar_delimiters():
    try:
        validate_dollar_quotes("DO $\nBEGIN NULL; END $;", "fixture.sql")
    except AssertionError as error:
        assert "invalid or bare dollar quote" in str(error)
    else:
        raise AssertionError("A bare dollar delimiter should be rejected")
