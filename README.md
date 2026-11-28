<div align="center">

# ApnaGhar

### Find a home. Manage a listing. Bring it all together.

An AI-assisted property discovery and management platform for **Patna, India** — connecting customers, verified brokers, and platform administrators.

**Project maintained and extended by Saurabh Kumar**

[Explore the interface](#a-look-inside) · [Watch the tour](#landing-page-tour) · [Run locally](#run-locally) · [Documentation](#documentation)

![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-PostgreSQL-3ECF8E?logo=supabase&logoColor=white)
![Market](https://img.shields.io/badge/Built%20for-Patna-0f7a52)

</div>

![ApnaGhar landing page](docs/assets/landing-page.webp)

## The project

ApnaGhar brings property discovery and day-to-day brokerage work into one application. Customers can describe what they need, browse homes, save favourites, and request visits. Approved brokers publish their own listings, upload photos, follow up with enquiries, and manage visits. Administrators verify broker access and monitor platform activity.

The customer experience, broker workspace, and Admin Hub share the same green-and-cream design language. Each role has its own navigation, sign-in flow, and responsibilities.

> **Project status:** Runs locally with configured services. There is no hosted demo linked here. Production rollout still needs a real end-to-end acceptance check and deployment configuration.

## A look inside

The screenshots below show the current application interface. Dashboard names, conversations, counts, and records are **illustrative preview data**, not live inventory or production activity. Previews do not expose real email addresses, credentials, or customer records.

### Customer dashboard

A conversational workspace for discovering homes, with direct access to **Browse**, **Saved**, and **My Properties**. The greeting follows the signed-in customer, and completed purchases/rentals have a dedicated page.

![Customer chat dashboard with a sample property-search conversation](docs/assets/customer-dashboard.webp)

### Broker dashboard

A focused workspace for verified brokers: listing statistics, recent enquiries, property management, visits, and analytics. Tools include property creation, CSV import, and Google Calendar access.

![Broker overview showing sample statistics and enquiries](docs/assets/broker-dashboard.webp)

### Admin dashboard

An overview of listing availability, sales, rentals, and broker applications. Separate **Properties** and **Brokers** pages keep detailed insights and account reviews out of the home screen.

![Admin overview with sample property totals and broker approval counts](docs/assets/admin-dashboard.webp)

## Landing-page tour

A short, silent walkthrough of the landing page, its feature section, and the home-discovery journey.

[![Animated landing-page walkthrough — click to open the MP4](docs/assets/landing-page-tour.gif)](docs/assets/landing-page-tour.mp4)

**[Watch or download the landing-page video (MP4)](docs/assets/landing-page-tour.mp4)** · [Static landing screenshot](docs/assets/landing-page.webp)

The animation plays directly in the README. The MP4 link opens the video file; playback or downloading depends on the viewer.

## What each role can do

| Customer | Verified broker | Administrator |
| --- | --- | --- |
| Sign in with an email code or configured Google login | Apply for an individual broker account | Review broker applications and identity details |
| Search properties through chat or browse filters | Sign in by email code after approval | Approve, reject, or suspend broker access |
| Save homes and manage a shortlist | Publish and edit owned listings | Monitor total, available, sold, and rented listings |
| Request property visits | Add photos with previews and upload retries | Explore property insights by locality |
| View completed purchases and rentals | Track enquiries, offers, and visits | Review broker account history |

**Broker verification is required; property-by-property approval is not.** Approved brokers can publish their own properties immediately. Broker requests enforce account status and ownership, including existing sessions after suspension.

## Features

- **Conversational discovery:** natural-language requirements, hybrid retrieval, metadata filters, and ranking over Patna inventory.
- **Customer accounts:** email-code authentication, optional Google sign-in, personalised greetings, saved homes, and completed transaction records.
- **Property media:** up to 10 selected photos per form submission, thumbnail previews, cover-photo ordering, JPEG/PNG/WebP validation, and retry handling that retains the created listing.
- **Broker CRM:** individual accounts, owned listings, enquiry pipeline, offer notes, analytics, CSV imports, and broker-confirmed visits.
- **Admin oversight:** application review, approval history, account suspension, platform totals, and property insights across separate admin pages.
- **AI provider fallback:** Gemini → Groq → OpenRouter, using your own configured keys.
- **Optional channels and integrations:** WhatsApp, Telegram, Gmail, Google Calendar, Fast2SMS, and n8n.

Patna inventory starts empty in a fresh installation. Add genuine listings through an approved broker account or the [CSV template](examples/patna-listings-template.csv). Demo screenshots do not seed the database.

## How it fits together

```mermaid
flowchart LR
    C[Customer experience] --> API[FastAPI application]
    B[Verified broker workspace] --> API
    A[Admin Hub] --> API
    API --> DB[(Supabase PostgreSQL + pgvector)]
    API --> MEDIA[Supabase Storage]
    API --> SEARCH[Local embeddings + retrieval]
    SEARCH --> AI[Gemini / Groq / OpenRouter]
    API --> OPTIONAL[Email, Calendar and messaging adapters]
```

| Layer | Technology |
| --- | --- |
| Backend | Python 3.11/3.12, FastAPI, Uvicorn |
| Interface | HTML, CSS, JavaScript, Clash Display and General Sans |
| Database and assets | Supabase, PostgreSQL, pgvector, Supabase Storage |
| Retrieval | FastEmbed/ONNX, local 384-dimensional embeddings, hybrid ranking |
| AI providers | Gemini, Groq, OpenRouter |
| Location enrichment | Geocoding and nearby points of interest |
| Validation | Python unittest suite and GitHub Actions |

## Run locally

The commands below use **Windows PowerShell**, from the project folder. For full service setup, follow [SETUP.md](docs/SETUP.md).

### 1. Install dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/setup_local.py
```

The setup script creates or completes your local `.env` and generates local secrets. Existing service credentials are preserved.

### 2. Configure services

Edit `.env` locally. The core database and AI settings are:

```dotenv
SUPABASE_URL=https://YOUR_PROJECT.supabase.co
SUPABASE_SERVICE_ROLE_KEY=YOUR_SERVER_ONLY_KEY

# Configure at least one provider.
GEMINI_API_KEY=YOUR_GEMINI_KEY
# GROQ_API_KEY=YOUR_GROQ_KEY
# OPENROUTER_API_KEY=YOUR_OPENROUTER_KEY

ADMIN_USERNAME=YOUR_ADMIN_USERNAME
ADMIN_PASSWORD=YOUR_ADMIN_PASSWORD
```

Keep the generated session/JWT secrets in place. `.env.example` describes all settings; **never put real secrets in the README, browser code, screenshots, or Git**.

Email-code sign-in needs `GMAIL_ADDRESS` and `GMAIL_APP_PASSWORD`. Customer Google sign-in additionally needs a configured `GOOGLE_OAUTH_CLIENT_ID`. See the [authentication setup instructions](docs/SETUP.md) before testing those flows.

### 3. Set up Supabase

For a **new database**, run [`supabase/setup.sql`](supabase/setup.sql) in the Supabase SQL Editor. It bundles migrations **001–008**. Alternatively, apply those individual migrations in order; use one setup approach.

For an existing installation, apply only missing migrations. Confirm the public `property-images` bucket is available for listing photos. Public asset buckets must contain material intended for customer-facing listings.

### 4. Start the application

```powershell
.\.venv\Scripts\python.exe scripts/check_config.py
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Open **[ApnaGhar locally](http://127.0.0.1:8000/)**. After initial setup, [`start.ps1`](start.ps1) is also available for later launches. Restart the server after changing `.env`.

On macOS/Linux, create the environment with `python3 -m venv .venv` and use `.venv/bin/python` in place of the Windows executable path. The first embedding operation downloads its model and then uses the local cache.

### Useful routes

| Page | Route |
| --- | --- |
| Landing page | `/` |
| Customer sign-in / chat | `/login` · `/chat` |
| Browse / saved / completed properties | `/properties/browse` · `/saved` · `/my-properties` |
| Broker application / sign-in | `/broker/apply` · `/broker/login` |
| Broker overview / listings / add property | `/broker` · `/broker/listings` · `/broker/add` |
| Admin sign-in / overview | `/admin/login` · `/admin` |
| Admin properties / broker management | `/admin/properties` · `/admin/brokers/manage` |
| Interactive API documentation | `/docs` |
| Process health / configuration readiness | `/health` · `/ready` |

## Validation

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The latest application suite passed **178 tests**. Coverage includes broker approval and ownership restrictions, email codes, Google sign-in verification, listing/photo flows, customer-visible cover photos, saved homes, completed transactions, Patna configuration, and AI fallback.

External services are mocked in automated tests. Browser checks cover desktop/mobile layouts and empty, populated, error, and retry states. These checks complement a real acceptance run; they do not replace live email delivery, an actual customer journey, or deployment testing.

## Project structure

```text
api/                   FastAPI routes, authentication, templates and browser scripts
agent/                 Conversation, requirement extraction, leads and visit workflows
broker/                Listing validation, CSV ingestion and property management
database/              Supabase persistence and broker ownership scoping
embeddings/            Local embedding model and indexing
rag/                   Retrieval, ranking and conversation grounding
enrichment/            Geocoding and nearby points of interest
notifications/         Email, WhatsApp, SMS, Calendar and reminders
interfaces/            Telegram polling client
supabase/              Database setup and ordered migrations
scripts/               Local setup, diagnostics and inventory tooling
examples/              Patna listing CSV template
docs/                  Setup, architecture, guides and project media
tests/                 Automated regression tests
city_config.py         Patna market and locality configuration
```

## Documentation

| Guide | What it covers |
| --- | --- |
| [Local setup](docs/SETUP.md) | Environment settings, database setup, authentication and optional services |
| [Broker accounts](docs/BROKERS.md) | Applications, admin reviews, broker access and ownership |
| [Patna inventory](docs/PATNA.md) | Market coverage, listing inputs and locality configuration |
| [API guide](docs/API.md) | Application routes and integration endpoints |
| [Architecture](docs/01_ARCHITECTURE.md) | Components and system design |
| [Data model](docs/02_DATA_MODEL.md) | Stored records and relationships |
| [Deployment](docs/DEPLOY.md) | Hosting and operational setup |
| [Live deployment checklist](docs/LIVE_DEPLOY_CHECKLIST.md) | Final checks before public rollout |

## Deployment notes

Run a **single worker** with the current in-memory OTP and message-deduplication state. Reminder and reply context also use ignored `runtime/` files; shared state is needed before horizontal scaling. Configure public HTTPS for webhook integrations and review deployment rate limits before opening public traffic.

Credentials, runtime state, OAuth tokens, and the virtual environment stay outside Git. Integration availability and charges depend on the configured providers. Distances shown by the app are approximate straight-line measurements, not travel routes.

## Author and attribution

**Saurabh Kumar** maintains and extends this ApnaGhar version, including its Patna-focused experience and the customer, broker, and admin improvements shown here.

The project builds on the collaboratively developed [Real_Estate_Automation](https://github.com/sarcasticpanda/Real_Estate_Automation) application. Credit for the original work remains with its contributors; see [NOTICE.md](NOTICE.md). The supplied source snapshot did not include a license, and this README does not assign a new license to that original work. Third-party assets and dependencies retain their respective rights.
