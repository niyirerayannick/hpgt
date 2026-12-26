# HPGT — Django redevelopment of the SEI public frontend

This is a working Django project created on 26 December 2026. It directly reuses the publicly served layout markup, styles and interaction scripts from the developer's SEI website, https://sei.org.rw/, under the developer's stated ownership. No Laravel/PHP backend, credentials, database, cPanel files or private information were recovered. The reference site was not modified. The original HPGT website, https://hpgt.org/, supplied public organizational information and the HPGT logo.

## Quick start (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_hpgt
python manage.py import_hpgt_content
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/ and http://127.0.0.1:8000/admin/.

For macOS/Linux, use `source .venv/bin/activate` instead.
SQLite is used by default. To select PostgreSQL, set POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_HOST and POSTGRES_PORT. Set DJANGO_SECRET_KEY, DJANGO_ALLOWED_HOSTS and DJANGO_DEBUG=0 before production and serve collected static/media through a reverse proxy or other production static/media service. No production deployment is included.

## Deploying with Coolify

1. In Coolify, add a resource from the GitHub repository and choose the **Docker Compose** build pack (`/docker-compose.yml`).
2. Set `DJANGO_SECRET_KEY` and `DJANGO_ALLOWED_HOSTS` (domains separated by commas, no `https://`). Create a key with `python -c "import secrets; print(secrets.token_urlsafe(50))"`.
3. Set `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL` and `DJANGO_SUPERUSER_PASSWORD` for the first admin account.
4. Give the `web` service its domain with the container port, for example `https://hpgt.org:8000`, then deploy.

The first start loads the content and photos in `deploy/seed/`. After that, the database and uploads live in the `hpgt_data` volume, and redeploying never overwrites them. Back up that volume regularly.

Before the first deployment, run `python manage.py export_site_data` to refresh `deploy/seed/` with local admin changes. Accounts and visitor messages are never exported.

## Preserved SEI public frontend

- Original Bootstrap classes, CSS and spacing stylesheet, typography references, responsive header, mobile menu, footer, SVG/WEBP decorative shapes, hero composition and carousel, cards, section ordering, breadcrumbs and responsive grid structure.
- Home (11 original sections), About, Team, Programs, Projects, News, Publications, Public Release, Media Mentions, Announcements, Events, Contact, Program Detail, Article Detail, Terms and Privacy layout shells.
- HPGT-specific pages are added using the recovered SEI page shell: Faith, Ethics, Families, Gallery, Daily Bible Verse, Sunday Services, Donate and Volunteer.
- Existing JS vendors: jQuery, Popper, Bootstrap, Swiper, AOS, Fancybox and PureCounter. Native Fetch/History progressive navigation replaces the main region without reloading the page. Ordinary links and forms still work with JavaScript disabled.
- Layouts use actual recovered public HTML and style assets, not a generic redesign.

## Content management
1. Website text: edit the seeded text keys (e.g. home_000 is the first hero heading).
2. Hero slides: upload approved HPGT photos to slide positions 0–3.
3. Page images: upload approved imagery for the shared breadcrumb, homepage and about photo positions.
4. Entries: create program, project, news, team, event, publication, partner, mention, announcement, release, family, gallery, devotional or service records. Set Published only after checking facts and images.
5. Site settings: enter verified contact details.
6. Inquiries: contact/volunteer messages received through the contact form are saved for staff review.

Seed is idempotent and does not overwrite edits. Publicly described program areas are seeded as published. Historical leadership details are seeded as drafts for confirmation. Missing organizational photos, statistics, partners, events, publications and donation details are deliberately withheld rather than fabricated. Several original HPGT photo URLs returned 404. Replace the visible HPGT photo placeholders in administration before launch. The placeholder and logo are the only HPGT images distributed.

`import_hpgt_content` loads the photos in `website/seed_media/` and the public text recovered from hpgt.org (live site and its 2024-2025 Internet Archive copies). It fills only empty image slots and unedited seeded text, so it is safe to run again.

## Verification
```bash
python manage.py test website
python manage.py check
python manage.py makemigrations --check --dry-run
```
Nine automated tests cover public routes, homepage layout section structure, dynamic publishing, article layout, editing copy, contact form validation, CSRF and local static references. Browser pixel comparison was not completed because the installed Chromium executable was absent and Playwright's download was blocked (HTTP 403). Therefore, a 100% visual match cannot yet be certified. The project preserves the actual recovered markup and CSS, but different content, logo dimensions and image placeholders affect rendering. Verify desktop and mobile screenshots against the current SEI site once a browser and approved HPGT assets are available. The dynamic empty states and extra HPGT pages intentionally differ in content.

## Asset permissions
The SEI design is used at the developer's instruction. Recovered public vendor/theme assets are included for local reconstruction; confirm that the existing theme and Font Awesome Pro licences permit use on the HPGT domain before deployment. Google Fonts are loaded from their original CDN. Confirm photo rights, partner names, contact details, legal policies, accessibility, SEO, production security, privacy, and consent before launch.

## Project organization
- config/: Django settings, routing and WSGI.
- website/: models, admin, forms, views, migrations, idempotent content seeding and tests.
- templates/site/: recovered frontend templates and editable text defaults.
- static/sei/: recovered design assets and JS libraries.
- static/hpgt/: brand logo, placeholder and compatibility/navigation code.

The live websites and domains have not been modified.
