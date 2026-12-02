import gettext
from enum import StrEnum

from .globals import locales_path

_TRANSLATORS_CACHE: dict[str, gettext.NullTranslations] = {}


class LANGUAGE(StrEnum):
    ES = "es"
    EN = "en"
    KO = "ko"


def get_translator(language: LANGUAGE) -> gettext.NullTranslations:
    if language in _TRANSLATORS_CACHE:
        return _TRANSLATORS_CACHE[language]

    translation = gettext.translation(
        "auctionator",
        localedir=locales_path,
        languages=[language.value],
        fallback=True,
    )

    _TRANSLATORS_CACHE[language] = translation

    return translation


def get_language_from_auction_data_dict(auction_data: dict) -> LANGUAGE:
    return LANGUAGE(
        auction_data["auction"]["language"]
        if (_au := auction_data.get("auction", {}))
        and isinstance(_au, dict)
        and _au.get("language")
        else LANGUAGE.EN.value
    )
