from pathlib import Path

from casa_ping.models import RentalEmail
from casa_ping.parsers.immobiliare_parser import ImmobiliareEmailParser


def test_parser_extracts_listing_urls_price_and_size() -> None:
    html = Path("tests/fixtures/immobiliare_email_sample.html").read_text(encoding="utf-8")
    email = RentalEmail(uid="1", subject="Alert", sender="alert@immobiliare.it", plain_text=None, html=html, raw=b"")

    listings = ImmobiliareEmailParser().parse(email)

    assert len(listings) == 2
    assert listings[0].listing_url == "https://www.immobiliare.it/annunci/123456789/"
    assert listings[0].listing_id == "123456789"
    assert listings[0].price_eur == 620
    assert listings[0].size_m2 == 38


def test_parser_plain_text_fallback() -> None:
    text = """
    Bilocale Torino - San Paolo €650/month 38 m2
    https://www.immobiliare.it/annunci/123456789/?utm_source=email
    """
    email = RentalEmail(uid="1", subject="Alert", sender=None, plain_text=text, html=None, raw=b"")

    listings = ImmobiliareEmailParser().parse(email)

    assert len(listings) == 1
    assert listings[0].price_eur == 650
    assert listings[0].size_m2 == 38


def test_parser_extracts_encoded_tracking_links() -> None:
    html = """
    <html><body>
      <div>
        <a href="https://example.com/r?u=https%3A%2F%2Fwww.immobiliare.it%2Fannunci%2F123456789%2F%3Futm_source%3Dmail">
          Bilocale in affitto
        </a>
        Torino - San Paolo € 620 38 m²
      </div>
    </body></html>
    """
    email = RentalEmail(uid="1", subject="Alert", sender=None, plain_text=None, html=html, raw=b"")

    listings = ImmobiliareEmailParser().parse(email)

    assert len(listings) == 1
    assert listings[0].listing_url == "https://www.immobiliare.it/annunci/123456789/"


def test_parser_extracts_immobiliare_click_tracking_listing() -> None:
    html = """
    <html><body>
      <table>
        <tr>
          <td>
            <a href="https://clicks.immobiliare.it/f/a/example-token">
              1-bedroom flat via Vespucci 53, Crocetta, Turin
            </a>
          </td>
        </tr>
        <tr><td>Crocetta</td></tr>
        <tr><td>€ 500/month</td></tr>
        <tr><td>20 m2 | 1 room | 1 bathroom</td></tr>
      </table>
    </body></html>
    """
    email = RentalEmail(uid="1", subject="Alert", sender=None, plain_text=None, html=html, raw=b"")

    listings = ImmobiliareEmailParser().parse(email)

    assert len(listings) == 1
    assert listings[0].listing_url == "https://clicks.immobiliare.it/f/a/example-token/"
    assert listings[0].title == "1-bedroom flat via Vespucci 53, Crocetta, Turin"
    assert listings[0].price_eur == 500
    assert listings[0].size_m2 == 20
