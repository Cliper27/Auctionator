import polib

from app.globals import locales_path


def main():
    for po_file in locales_path.rglob("*.po"):
        polib.pofile(po_file).save_as_mofile(str(po_file.with_suffix(".mo")))


if __name__ == "__main__":
    main()
