from __future__ import annotations

import email
import imaplib
import logging
from email.header import decode_header
from email.message import Message
from email.utils import parseaddr
from typing import cast

from casa_ping.config import Settings
from casa_ping.models import RentalEmail

logger = logging.getLogger(__name__)


class ImapClientError(RuntimeError):
    """Raised for IMAP connection, authentication, or fetch failures."""


class ImapEmailClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._conn: imaplib.IMAP4_SSL | None = None

    def __enter__(self) -> "ImapEmailClient":
        self.connect()
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        self.close()

    def connect(self) -> None:
        try:
            conn = imaplib.IMAP4_SSL(self.settings.imap_host, self.settings.imap_port)
            conn.login(self.settings.imap_username, self.settings.imap_password)
            status, _ = conn.select(self.settings.imap_folder)
        except imaplib.IMAP4.error as exc:
            detail = str(exc) or exc.__class__.__name__
            raise ImapClientError(
                "Gmail IMAP login failed. Check username, app password, IMAP settings, "
                f"and Google security policy. IMAP response: {detail}"
            ) from exc
        except OSError as exc:
            raise ImapClientError(f"Could not connect to IMAP server {self.settings.imap_host}.") from exc
        if status != "OK":
            raise ImapClientError(f"Could not select IMAP folder {self.settings.imap_folder!r}.")
        self._conn = conn

    def close(self) -> None:
        if not self._conn:
            return
        try:
            self._conn.close()
        except imaplib.IMAP4.error:
            pass
        try:
            self._conn.logout()
        except imaplib.IMAP4.error:
            pass
        self._conn = None

    def fetch_emails(self) -> list[RentalEmail]:
        conn = self._require_conn()
        criteria = self._search_criteria()
        first_criterion, *remaining_criteria = criteria
        status, data = conn.uid("search", first_criterion, *remaining_criteria)
        if status != "OK":
            raise ImapClientError("IMAP search failed.")

        uids = data[0].split() if data and data[0] else []
        selected = uids[: self.settings.max_emails_per_run]
        emails: list[RentalEmail] = []
        for uid_bytes in selected:
            uid = uid_bytes.decode("ascii", errors="replace")
            status, fetched = conn.uid("fetch", uid, "(RFC822)")
            if status != "OK" or not fetched:
                logger.warning("Failed to fetch email", extra={"email_uid": uid})
                continue
            raw = self._raw_from_fetch(fetched)
            if raw is None:
                logger.warning("Fetched email had no RFC822 payload", extra={"email_uid": uid})
                continue
            emails.append(self._parse_raw_email(uid, raw))
        return emails

    def mark_as_read(self, uid: str) -> None:
        conn = self._require_conn()
        status, _ = conn.uid("store", uid, "+FLAGS", "(\\Seen)")
        if status != "OK":
            raise ImapClientError(f"Failed to mark email {uid} as read.")

    def _require_conn(self) -> imaplib.IMAP4_SSL:
        if self._conn is None:
            raise ImapClientError("IMAP client is not connected.")
        return self._conn

    def _search_criteria(self) -> list[str]:
        criteria = ["UNSEEN"] if self.settings.only_unread else ["ALL"]
        if self.settings.imap_search_from:
            criteria.extend(["FROM", f'"{self.settings.imap_search_from}"'])
        return criteria

    @staticmethod
    def _raw_from_fetch(fetched: list[bytes | tuple[bytes, bytes]]) -> bytes | None:
        for item in fetched:
            if isinstance(item, tuple) and len(item) >= 2:
                return item[1]
        return None

    @staticmethod
    def _parse_raw_email(uid: str, raw: bytes) -> RentalEmail:
        msg = email.message_from_bytes(raw)
        subject = _decode_mime_header(msg.get("Subject", ""))
        sender = parseaddr(_decode_mime_header(msg.get("From", "")))[1] or None
        plain_text, html = _extract_bodies(msg)
        return RentalEmail(uid=uid, subject=subject, sender=sender, plain_text=plain_text, html=html, raw=raw)


def _decode_mime_header(value: str) -> str:
    parts: list[str] = []
    for content, encoding in decode_header(value):
        if isinstance(content, bytes):
            parts.append(content.decode(encoding or "utf-8", errors="replace"))
        else:
            parts.append(content)
    return "".join(parts)


def _extract_bodies(msg: Message) -> tuple[str | None, str | None]:
    plain_parts: list[str] = []
    html_parts: list[str] = []

    if msg.is_multipart():
        for part in msg.walk():
            disposition = (part.get("Content-Disposition") or "").lower()
            if "attachment" in disposition:
                continue
            _append_body_part(part, plain_parts, html_parts)
    else:
        _append_body_part(msg, plain_parts, html_parts)

    return ("\n".join(plain_parts) or None, "\n".join(html_parts) or None)


def _append_body_part(part: Message, plain_parts: list[str], html_parts: list[str]) -> None:
    content_type = part.get_content_type()
    if content_type not in {"text/plain", "text/html"}:
        return
    payload = part.get_payload(decode=True)
    if payload is None:
        raw_payload = part.get_payload()
        if not isinstance(raw_payload, str):
            return
        text = raw_payload
    else:
        charset = part.get_content_charset() or "utf-8"
        text = cast(bytes, payload).decode(charset, errors="replace")

    if content_type == "text/plain":
        plain_parts.append(text)
    else:
        html_parts.append(text)
