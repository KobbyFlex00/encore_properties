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

## 1. Create the Neon database

1. Sign up at https://neon.tech and create a project (choose the region closest
   to your visitors, e.g. **AWS Europe (Frankfurt)** for Ghana).
2. On the project dashboard click **Connect**, turn **Connection pooling ON**,
   and copy the connection string. It looks like:

   ```
   postgresql://neondb_owner:XXXX@ep-something-pooler.eu-central-1.aws.neon.tech/neondb?sslmode=require
   ```

   The host must contain **`-pooler`**: serverless functions open many short
   connections and the pooler handles that.

## 2. Copy your data from Render to Neon

On your own computer (needs PostgreSQL client tools: `pg_dump`, `pg_restore`,
version 16 or newer).

1. In Render, open your PostgreSQL database → **Connect** → copy the
   **External Database URL**.
2. Dump the Render database:

   ```bash
   pg_dump --no-owner --no-acl -Fc "RENDER_EXTERNAL_DATABASE_URL" -f encore.dump
   ```

3. Restore into Neon. For the restore, use the **direct** (non-pooled) string:
   the same URL **without** `-pooler` in the host.

   ```bash
   pg_restore --no-owner --no-acl -d "NEON_DIRECT_DATABASE_URL" encore.dump
   ```

4. Check it worked (run from the project folder, with requirements installed):

   ```bash
   DATABASE_URL="NEON_DIRECT_DATABASE_URL" python manage.py migrate
   DATABASE_URL="NEON_DIRECT_DATABASE_URL" python manage.py shell -c "from core.models import Property; print(Property.objects.count())"
   ```

   `migrate` should say "No migrations to apply" and the count should match the
   live site. Your admin username/password come across with the data.

   *Starting fresh instead?* Skip the dump/restore, run the `migrate` command
   above, then `python manage.py createsuperuser` with the same `DATABASE_URL`.

## 3. Deploy to Vercel

1. Sign up at https://vercel.com with your GitHub account.
2. **Add New → Project** → import `KobbyFlex00/encore_properties`.
   Vercel detects Django automatically (it reads `WSGI_APPLICATION` from
   `encore_project/settings.py`). Leave build settings at their defaults.
3. Before clicking Deploy, open **Environment Variables** and add:

   | Name                    | Value                                                   |
   | ----------------------- | ------------------------------------------------------- |
   | `DEBUG`                 | `False`                                                 |
   | `SECRET_KEY`            | a long random string (can reuse the one from Render)     |
   | `DATABASE_URL`          | the Neon **pooled** string (with `-pooler`)             |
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
   `/admin/` (log in, open a property).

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

## 5. Shut down Render

Once the domain serves from Vercel and everything checks out, **suspend** the
Render web service and database, wait a few days, then delete them. That ends
the Render charges.

---

## Notes

* **Running migrations later:** after changing models, run
  `DATABASE_URL="NEON_DIRECT_DATABASE_URL" python manage.py migrate` from your
  computer before (or right after) pushing. Vercel does not run migrations.
* **Static files** (favicons, admin CSS) are served by WhiteNoise straight from
  the source folders; no `collectstatic` step is needed.
* **Neon free plan** suspends the database after ~5 minutes idle; the first
  visit after that takes about a second longer. Limits: 0.5 GB storage, which
  is plenty for this site's text data (photos are on Cloudinary).
* **Vercel Hobby plan** is for non-commercial use under Vercel's terms. If you
  want to be strictly within them for a business site, the Pro plan is $20/month;
  alternatives with a free tier for commercial Django apps include
  Koyeb or PythonAnywhere.
* **Local development** is unchanged: copy `.env.example` to `.env`, leave
  `DATABASE_URL` blank to use SQLite, and run `python manage.py runserver`.
