# Deploying Encore Properties on Vercel + Neon (free)

This app is a single Django project: the pages, the `/admin` dashboard and the
database code all live together. It runs on **Vercel** as one Python serverless
function, with data in a **Neon** PostgreSQL database. Property and team photos
stay on **Cloudinary** (unchanged).

| Piece                  | Before (Render)        | After                           | Cost            |
| ---------------------- | ---------------------- | ------------------------------- | --------------- |
| Website + admin        | Render Web Service     | Vercel (Hobby plan)             | Free            |
| Database               | Render PostgreSQL      | Neon (Free plan)                | Free            |
| Photos                 | Cloudinary             | Cloudinary                      | Free tier       |

> Keep Render running until the last step, so the live site has no downtime.

---

## 1. The Neon database

The Neon project (`plain-recipe-57202446` "encore-properties-prod", branch
`production`, region AWS Europe Central 1 / Frankfurt) is already linked to this
repo through `neon.ts` and `.neon`. Its data was imported from Render with
Neon's Import Data Assistant (see step 2).
Run these **inside the project folder** on your computer (the CLI reads the
project from the `.neon` file there; run elsewhere it says "Multiple projects
found"). Windows PowerShell example:

```powershell
git clone https://github.com/KobbyFlex00/encore_properties.git
cd encore_properties
git checkout claude/vigilant-carson-asosqz   # or main, once merged
npm install          # installs @neon/config, which neon.ts needs
neon env pull
```

Outside the folder, name the project explicitly instead:
`neon env pull --project-id plain-recipe-57202446 --branch production`

This writes `.env.local` (git-ignored) with, among others:

* `DATABASE_URL`: **pooled** connection (host has `-pooler`); the website uses it.
* `DATABASE_URL_UNPOOLED`: **direct** connection, for migrations and dumps.

Django reads `.env.local` automatically and switches to the direct URL by
itself for `manage.py migrate`, `createsuperuser`, `loaddata` etc.

> **`.env.local` points at the live database.** Anything you add, edit or
> delete in the admin of a local `runserver` changes the real website's data.
> For experiments, work on a throwaway Neon branch instead:
> `neon env pull --branch dev` after creating a `dev` branch in the Neon
> console (or rename `.env.local` to fall back to local SQLite). Stop a running
> `runserver` (Ctrl+C) and start it again after either change: Django reads
> these files only at startup, so a running server keeps using the live database.
>
> `neon env pull` does not include the Cloudinary or Gmail settings. Put
> `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY` and `CLOUDINARY_API_SECRET`
> (copied from Render → your web service → Environment) in a `.env` file next
> to `manage.py`, or pages with photos fail with
> "Must supply cloud_name in tag or in configuration".
>
> To test the contact form locally, also add `EMAIL_HOST_USER` and
> `EMAIL_HOST_PASSWORD` (the Gmail app password, also on Render's Environment
> page). Without them the form still shows "sent", but no email goes out; the
> failure is only logged as "Contact form email failed to send" in the terminal.

## 2. Copy your data from Render to Neon

**Done on 14 Dec 2026** with Neon's **Import Data Assistant** (Projects →
Import data → Render's *External* Database URL + `?sslmode=require`). It
imported into a branch named `import`, which was then made the default branch
and renamed `production`. To re-sync later, use either the assistant (new
project) or the `pg_dump` / `pg_restore` method below.

> **Edit freeze:** from the moment you take the dump until the domain points
> at Vercel (end of step 4), don't add or edit listings/team members in the
> Render admin. Anything changed on Render after the dump won't be in Neon.
> If you did edit something, repeat the dump and restore (add `--clean` to
> `pg_restore`) right before switching DNS.

On your own computer (needs PostgreSQL client tools: `pg_dump`, `pg_restore`,
version 18 or newer: the Render and Neon servers run PostgreSQL 18, and an
older `pg_dump` refuses to dump a newer server).

1. In Render, open your PostgreSQL database → **Connect** → copy the
   **External Database URL**.
2. Dump the Render database:

   ```bash
   pg_dump --no-owner --no-acl -Fc "RENDER_EXTERNAL_DATABASE_URL" -f encore.dump
   ```

3. Restore into Neon using the **direct** string (`DATABASE_URL_UNPOOLED`
   in `.env.local`, no `-pooler` in the host).

   ```bash
   pg_restore --no-owner --no-acl -d "NEON_DIRECT_DATABASE_URL" encore.dump
   ```

4. Check it worked (run from the project folder, with requirements installed):

   ```bash
   python manage.py migrate
   python manage.py shell -c "from core.models import Property; print(Property.objects.count())"
   ```

   `migrate` should say "No migrations to apply" and the count should match the
   live site. Your admin username/password come across with the data.

   *Starting fresh instead?* Skip the dump/restore, run the `migrate` command
   above, then `python manage.py createsuperuser`.

## 3. Deploy to Vercel

1. Sign up at https://vercel.com with your GitHub account.
2. **Add New → Project** → import `KobbyFlex00/encore_properties`.
   Vercel detects Django automatically (it reads `WSGI_APPLICATION` from
   `encore_project/settings.py`; `vercel.json` pins the Django preset so the
   Neon `package.json` isn't mistaken for a Node app). Leave build settings at
   their defaults.
3. Before clicking Deploy, open **Environment Variables** and add:

   | Name                    | Value                                                   |
   | ----------------------- | ------------------------------------------------------- |
   | `DEBUG`                 | `False`                                                 |
   | `SECRET_KEY`            | a long random string (can reuse the one from Render)     |
   | `DATABASE_URL`          | the Neon **pooled** string (with `-pooler`)             |
   | `DATABASE_URL_UNPOOLED` | the Neon **direct** string (no `-pooler`)               |
   | `CLOUDINARY_CLOUD_NAME` | from Render's env vars / Cloudinary dashboard           |
   | `CLOUDINARY_API_KEY`    | 〃                                                      |
   | `CLOUDINARY_API_SECRET` | 〃                                                      |
   | `EMAIL_HOST_USER`       | Gmail address used for the contact form                |
   | `EMAIL_HOST_PASSWORD`   | Gmail App Password                                      |

   `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` already default to
   `*.vercel.app` and `encorepropertieslimited.com` (+ `www`), so you don't need
   to set them unless you add another domain.

   Tip: copy the values straight from Render → your service → **Environment**.

4. Click **Deploy**. When it finishes, open the `*.vercel.app` link and check:
   home page, a property page, `/about/`, `/contact/` (send a test message) and
   `/admin/` (log in, open a property). If the test message doesn't reach the
   Gmail inbox, open **Vercel → Logs** and look for
   "Contact form email failed to send": it shows why.

## 4. Move the domain

1. In Vercel: **Project → Settings → Domains** → add
   `encorepropertieslimited.com` and `www.encorepropertieslimited.com`.
2. Vercel shows the DNS records to set. At your domain registrar, replace the
   Render records with Vercel's (usually):

   | Type  | Host  | Value                  |
   | ----- | ----- | ---------------------- |
   | A     | `@`   | `76.76.21.21`          |
   | CNAME | `www` | `cname.vercel-dns.com` |

   Use exactly what the Vercel Domains page shows if it differs. Remove old
   Render A/CNAME/AAAA records for `@` and `www`.
3. Wait for Vercel to show **Valid Configuration** and issue the SSL
   certificate (minutes to a few hours).
4. Only now resume admin edits, on the new site.

## 5. Shut down Render

Once the domain serves from Vercel, everything checks out, and nobody has
edited data on Render since the dump, **suspend** the
Render web service and database, wait a few days, then delete them. That ends
the Render charges.

---

## Notes

* **Running migrations later:** Vercel does not run migrations. After changing
  models, run `python manage.py migrate` from your computer (with `.env.local`
  pulled) **before** merging/pushing to `main`, so the database is ready when
  the new code goes live. Prefer additive changes (new nullable columns/tables)
  so the old code keeps working against the migrated database.
* **Photo upload size:** Vercel accepts request bodies up to 4.5 MB, so a
  single admin upload larger than that is rejected. Resize big phone photos
  (e.g. to ~2000 px wide, which Cloudinary still serves sharply) before
  uploading.
* **Vercel region:** the database is in Frankfurt, so `vercel.json` pins the
  function region to Frankfurt (`fra1`) to keep queries fast.
* **Static files** (favicons, admin CSS) are served by WhiteNoise straight from
  the source folders; no `collectstatic` step is needed.
* **Neon free plan** suspends the database after ~5 minutes idle; the first
  visit after that takes about a second longer. Limits: 0.5 GB storage, which
  is plenty for this site's text data (photos are on Cloudinary).
* **Vercel Hobby plan** is for non-commercial use under Vercel's terms. If you
  want to be strictly within them for a business site, the Pro plan is $20/month;
  alternatives with a free tier for commercial Django apps include
  Koyeb or PythonAnywhere.
* **Local development:** copy `.env.example` to `.env`, fill in the Cloudinary
  values, and run `python manage.py runserver`. If `.env.local` exists (from `neon env pull`)
  you're using the real Neon database; rename it to use local SQLite instead.
  Settings precedence: real environment variables > `.env.local` > `.env`.
