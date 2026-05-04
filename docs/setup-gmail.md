# Gmail Setup

CasaPing reads Immobiliare.it saved-search alerts from Gmail over secure IMAP.

1. Create a dedicated Gmail account for rental alerts.
2. Enable 2-Step Verification on that account.
3. Create a Google App Password for CasaPing. Google may display it as grouped text like `abcd efgh ijkl mnop`; CasaPing accepts that, but storing it as `abcdefghijklmnop` is clearer.
4. Enable IMAP in Gmail settings.
5. Create saved searches on Immobiliare.it using this dedicated address.
6. Add `IMAP_USERNAME` and `IMAP_PASSWORD` to your local `.env` or Render environment.

If login still fails, generate a new App Password. Do not use your normal Gmail account password.

Avoid using your personal Gmail account. The app password must be treated like a real password and must never be committed to Git.
