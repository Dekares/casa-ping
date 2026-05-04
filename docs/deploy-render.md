# Deploy on Render

CasaPing is designed to run as a Render Cron Job.

1. Fork the repository on GitHub.
2. In Render, create a new Cron Job or use the Blueprint from `render.yaml`.
3. Connect the forked GitHub repository.
4. Set the build command:
   `pip install -r requirements.txt && pip install .`
5. Set the start command:
   `python -m casa_ping.main`
6. Set the schedule:
   `*/10 * * * *`
7. Add all required environment variables.
8. Trigger a manual run.
9. Check Render logs for configuration, IMAP, parser, and Telegram errors.

Use `DRY_RUN=true` for the first deployment. Switch to `DRY_RUN=false` only after logs show that parsing and filtering work as expected.
