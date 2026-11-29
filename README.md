# Daily Goals

A to-do list where each item tracks the percentage of days it's been checked
off, out of the days it's been on the list.

## Running locally

```bash
pip install -r requirements.txt
python server.py
```

Opens on http://localhost:5000. With no `DATABASE_URL` set, it uses a local
`habits.db` SQLite file (gitignored) — fine for development.

## Deploying to Render

**Important:** Render's free web-service filesystem is wiped on every
redeploy and restart. A local SQLite file will NOT persist in production —
you'll lose all check-in history on the next deploy. Before deploying, set up
a free external Postgres database (e.g. [Supabase](https://supabase.com) or
[Neon](https://neon.tech)) and add its connection string as the
`DATABASE_URL` environment variable in the Render dashboard (Settings →
Environment). The app automatically uses Postgres instead of SQLite whenever
`DATABASE_URL` is set — no code changes needed.

Then push to GitHub and connect the repo on Render (or `render.yaml` is
already set up for one-click Blueprint deploy), making sure to fill in
`DATABASE_URL` under the service's environment variables.

## How the percentage works

`percentage = (days checked) / (days since the item was added, inclusive of today)`

Today counts as a day on the list immediately — if you haven't checked
something off yet today, it drags the percentage down until you do.
