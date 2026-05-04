from casa_ping.utils.text import canonicalize_url, extract_listing_id, normalize_text, parse_price_eur, parse_size_m2


def test_normalize_text_collapses_whitespace() -> None:
    assert normalize_text("  Torino\n\n San   Paolo ") == "Torino San Paolo"


def test_parse_price_eur_formats() -> None:
    assert parse_price_eur("€ 650") == 650
    assert parse_price_eur("650€/mese") == 650
    assert parse_price_eur("1.200 €") == 1200


def test_parse_size_m2_formats() -> None:
    assert parse_size_m2("38 m²") == 38
    assert parse_size_m2("42 mq") == 42
    assert parse_size_m2("55 m2") == 55


def test_url_helpers() -> None:
    url = canonicalize_url("https://www.immobiliare.it/annunci/123456789/?utm_source=email")
    assert url == "https://www.immobiliare.it/annunci/123456789/"
    assert extract_listing_id(url) == "123456789"
