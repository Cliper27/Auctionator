default:
    @just --list

# Sync venv
[group("code")]
sync:
    uv sync --dev

# format and lint
[group("code")]
check:
    uv run ruff check --fix
    uv run ruff format .
    uv run mypy .

# Create the database
[group("database")]
create:
    uv run create_schema.py

# Extract strings from source code into the POT template
[group("i18n")]
extract:
    uv run pybabel extract -F babel.cfg -o locales/auctionator.pot .

# Update all existing translations from the POT template
[group("i18n")]
update:
    uv run pybabel update -i locales/auctionator.pot -d locales -D auctionator

# Compile PO files into MO files
[group("i18n")]
compile:
    uv run pybabel compile -d locales -D auctionator

# Create a new language
[group("i18n")]
init lang:
    uv run pybabel init -i locales/auctionator.pot -d locales -D auctionator -l {{lang}}
