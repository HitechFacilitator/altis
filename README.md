<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=2,8,20&height=180&section=header&text=TravelPro&fontSize=46&fontColor=ffffff&animation=fadeIn&fontAlignY=35&desc=Travel%20Agency%20CRM%20Platform&descAlignY=55&descSize=16" width="100%"/>

<img src="https://readme-typing-svg.demolab.com/?font=Fira+Code&weight=500&size=20&duration=3000&pause=800&color=58A6FF&center=true&vCenter=true&width=700&lines=Django+6+and+Python+3.13+CRM+Platform;REST+API+with+DRF+and+OpenAPI+Docs;Async+Tasks+via+Celery+and+Redis;PDF+Documents+with+WeasyPrint;Secure+Auth+with+MFA+and+Argon2" alt="Typing SVG" />

<br/>

![Python](https://img.shields.io/badge/Python_3.13-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django_6-092E20?style=for-the-badge&logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-DC382D?style=for-the-badge&logo=redis&logoColor=white)
![Celery](https://img.shields.io/badge/Celery-37814A?style=for-the-badge&logo=celery&logoColor=white)
![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS_4-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)

![Stars](https://img.shields.io/github/stars/HitechFacilitator/altis?style=for-the-badge&color=gold)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

</div>

> 📦 **Naming note:** the repository is called `altis`, but the product itself is **TravelPro** (`name = "travelpro"` in `pyproject.toml`, `name = "tchokoss"` in `package.json`). Consider renaming the repo to `travelpro` for clarity, or explain the naming in this section if it's intentional.

<a id="overview"></a>
## 📖 Overview

**TravelPro** is a CRM built for a travel agency — managing clients, bookings, and travel documents through a secure, async-capable Django platform. It ships with a REST API (auto-documented via OpenAPI), multi-factor authentication, background task processing, and PDF generation for travel documents.

Built on the battle-tested [Cookiecutter Django](https://github.com/cookiecutter/cookiecutter-django) foundation, styled with TailwindCSS 4 and Flowbite.

<p align="center">
  <a href="#features">Features</a> •
  <a href="#architecture">Architecture</a> •
  <a href="#tech-stack">Tech Stack</a> •
  <a href="#getting-started">Getting Started</a> •
  <a href="#background-tasks">Background Tasks</a> •
  <a href="#testing--quality">Testing & Quality</a> •
  <a href="#deployment">Deployment</a>
</p>

---

<a id="features"></a>
## ✨ Features

- 🔐 **Secure authentication** — `django-allauth` with MFA support, passwords hashed with Argon2
- 🔌 **REST API** — Django REST Framework with auto-generated OpenAPI docs via `drf-spectacular`
- ⚡ **Background & scheduled tasks** — Celery workers + Celery Beat, backed by Redis
- 📄 **Document generation** — WeasyPrint renders HTML/CSS straight to PDF (itineraries, invoices, quotes)
- 📧 **Transactional email** — `django-anymail`
- 🌍 **Internationalization-ready** — dedicated `locale/` folder for multi-language support
- 🎨 **Modern styling** — TailwindCSS 4 + Flowbite, alongside crispy-forms/Bootstrap5 for classic Django forms
- 🚀 **Production-ready serving** — Gunicorn + Whitenoise for static files
- 🧪 **Serious testing & type safety** — pytest, factory-boy, mypy with Django/DRF stubs, Ruff, djLint

---

<a id="architecture"></a>
## 🏗️ Architecture

```mermaid
flowchart TD
    A["🌐 Django Templates<br/>Tailwind 4 + Flowbite + Bootstrap5 forms"] --> B["🐍 Django 6 App"]
    C["📱 External Clients"] -->|REST calls| D["🔌 DRF + drf-spectacular<br/>OpenAPI docs"]
    D --> B
    B --> E["🔐 django-allauth<br/>MFA + Argon2 hashing"]
    B --> F[("PostgreSQL")]
    B --> G["⚡ Redis"]
    G --> H["🔄 Celery Worker"]
    G --> I["⏰ Celery Beat<br/>Periodic tasks"]
    B --> J["📄 WeasyPrint<br/>PDF generation"]
    B --> K["📧 django-anymail<br/>Transactional email"]
```

---

<a id="tech-stack"></a>
## 🛠️ Tech Stack

| Layer | Technologies |
|---|---|
| **Language / Runtime** | Python 3.13 |
| **Framework** | Django 6.0 |
| **API** | Django REST Framework · drf-spectacular (OpenAPI) |
| **Auth & Security** | django-allauth (+ MFA) · Argon2 · django-cors-headers |
| **Async / Scheduling** | Celery 5.6 · django-celery-beat · Redis (+ hiredis) |
| **Database** | PostgreSQL (psycopg 3) |
| **Documents & Media** | WeasyPrint (PDF) · Pillow (images) |
| **Email** | django-anymail |
| **Frontend Styling** | TailwindCSS 4 · Flowbite · django-crispy-forms + crispy-bootstrap5 |
| **Static & Serving** | Whitenoise · Gunicorn |
| **Testing & Quality** | pytest · pytest-django · factory-boy · coverage · mypy (+ django-stubs, drf-stubs) · Ruff · djLint · pre-commit |
| **Docs** | Sphinx · Read the Docs config |
| **Package management** | uv (Python) · npm (Tailwind/Flowbite build) |

---

<a id="getting-started"></a>
## 🚀 Getting Started

### Prerequisites
- Python 3.13
- [uv](https://docs.astral.sh/uv/) package manager
- Node.js (for the Tailwind/Flowbite build)
- A running PostgreSQL instance
- A running Redis instance (required for Celery)

### Installation

```bash
git clone https://github.com/HitechFacilitator/altis.git
cd altis
uv sync
npm install
```

<details>
<summary><strong>Environment variables</strong></summary>

<br/>

> This project follows Cookiecutter Django conventions — see the [settings documentation](https://cookiecutter-django.readthedocs.io/en/latest/1-getting-started/settings.html) for the full list. At minimum you'll need database, Redis, and Django secret key configuration. `merge_production_dotenvs_in_dotenv.py` is included to merge split `.envs/` files into a single `.env` for local use.

</details>

### Run migrations & create a superuser

```bash
uv run python manage.py migrate
uv run python manage.py createsuperuser
```

### Build the frontend assets

```bash
npm run dev     # watches and rebuilds Tailwind CSS
# or for a one-off production build:
npm run build
```

### Start the dev server

```bash
uv run python manage.py runserver
```

<details>
<summary><strong>Setting up users</strong></summary>

<br/>

- For a **normal user account**, sign up through the UI. You'll see a simulated email verification message in the console — copy the link into your browser to verify.
- For a **superuser account**, run `uv run python manage.py createsuperuser`.
- Tip: stay logged in as a normal user in one browser and as the superuser in another to test both experiences side by side.

</details>

---

<a id="background-tasks"></a>
## ⚡ Background Tasks (Celery)

This app uses Celery for background and scheduled work.

```bash
cd travelpro
uv run celery -A config.celery_app worker -l info
```

For [periodic tasks](https://docs.celeryq.dev/en/stable/userguide/periodic-tasks.html), run Celery Beat as its own process:

```bash
cd travelpro
uv run celery -A config.celery_app beat
```

> Run these from the same folder as `manage.py` — Celery's autodiscovery depends on it. Embedding beat inside the worker (`-B` flag) works too, but isn't recommended for production.

---

<a id="testing--quality"></a>
## 🧪 Testing & Quality

```bash
uv run pytest                    # run the test suite
uv run coverage run -m pytest    # run tests with coverage
uv run coverage html             # generate an HTML coverage report
uv run mypy travelpro            # type-check the codebase
```

Ruff (linting) and djLint (template linting) run via `pre-commit` — install the hooks with `pre-commit install` after cloning.

---

<a id="deployment"></a>
## 🚢 Deployment

A `Procfile` is included for Heroku-style platforms (Heroku, Railway, etc.), with Gunicorn serving the app and Whitenoise handling static files.

---

<a id="roadmap"></a>
## 🗺️ Roadmap

Ideas for what's next — edit freely to match your real plans:

- [ ] Replace the placeholder author (`Daniel Roy Greenfeld`, the Cookiecutter Django default) in `pyproject.toml` with your own details
- [ ] Fill in the [Settings](https://cookiecutter-django.readthedocs.io/en/latest/1-getting-started/settings.html) and [Deployment](https://cookiecutter-django.readthedocs.io/en/latest/1-getting-started/settings.html) sections with your actual production setup
- [ ] Document the REST API endpoints (drf-spectacular already generates the OpenAPI schema — expose it via Swagger UI or Redoc)
- [ ] Decide on one CSS approach (Tailwind/Flowbite vs. Bootstrap5/crispy-forms) to avoid maintaining two styling systems

---

## 🤝 Contributing

Issues and pull requests are welcome. For major changes, please open an issue first to discuss what you'd like to change.

## 📄 License

This project is licensed under the **MIT License**.

---

<div align="center">

Made with ❤️ by **[Kengne Moise](https://github.com/HitechFacilitator)** — Founder @ SOLVEX

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=2,8,20&height=90&section=footer" width="100%"/>

</div>
