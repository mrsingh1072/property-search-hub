# Verified broker accounts

ApnaGhar verifies brokers. Approved brokers publish their own Patna listings
immediately; properties do not enter an approval queue.

## Finish an existing installation

1. In Supabase SQL Editor, run `supabase/migrations/007_verified_broker_accounts.sql`
   after migrations 001–006. A new project can run `supabase/setup.sql` instead.
2. Run `python scripts/setup_local.py` to add any missing local admin settings.
   Existing database and AI credentials are preserved.
3. Restart the server. Open `/admin/login` and use `ADMIN_USERNAME` and
   `ADMIN_PASSWORD` from your local `.env`. Keep these values private.
4. Open `/broker/apply` and submit the broker's real name, email, Indian phone,
   agency and verification reference. No broker password is required.
5. At `/admin`, inspect the application and verify identity, contact ownership
   and business details through your own verification process. Only then approve
   the broker. The application itself is not proof of identity.
6. The broker signs in at `/broker/login` with a one-time code sent to their approved email address. They can
   add a property, upload a CSV, and manage their own listings, leads and visits.

Registration creates a passwordless Supabase Auth identity and a pending,
inactive broker record. It sends no email. Admin approval activates the broker
through an audited database operation. Sign-in then requires a six-digit code
sent through the same Gmail SMTP configuration used for buyer codes.

Configure `GMAIL_ADDRESS` and `GMAIL_APP_PASSWORD` in local `.env`. Enable Google
2-Step Verification and create an app password at
[Google App passwords](https://myaccount.google.com/apppasswords).
Use the generated app password rather than your Google account password.
See [Google's instructions](https://support.google.com/accounts/answer/185833).
Restart the server after editing settings.

Codes expire after 10 minutes, work once, and are invalidated after five wrong
attempts. Resend has a 60-second cooldown, and endpoints also limit requests per
IP. Buyer and broker codes are isolated. Email delivery failures never issue a
session. Existing approved brokers can use email codes without reapplying.
Existing password-based broker sessions must sign in again with a code.

Broker sessions are server-signed, expire after one hour, and check the linked
broker's current approval on every private request. They have a separate audience
from both customer and admin sessions. Admin credentials remain local.

The code store is process-local: run one Uvicorn worker for this local setup.
Restarting the app invalidates pending codes. Before scaling to multiple workers
or hosts, replace the store and rate limits with shared persistent storage.

## Admin account

Only these admin settings belong in local `.env`:

```dotenv
ADMIN_USERNAME=admin
ADMIN_PASSWORD=YOUR_PRIVATE_PASSWORD_AT_LEAST_12_CHARACTERS
ADMIN_SESSION_SECRET=YOUR_PRIVATE_RANDOM_SECRET_AT_LEAST_32_CHARACTERS
```

Setup generates strong private values. Do not paste them into chat, commit them,
or put the service key in browser code. Existing customer `JWT_SECRET` remains
separate. Old `BROKER_TOKEN`, `BROKER_USERNAME` and `BROKER_PASSWORD` credentials
no longer authorize broker access. Changing the admin password invalidates prior
admin sessions after the server reloads its environment.

## Access and suspension

- Pending, rejected, suspended and inactive accounts cannot access the console.
- Every staff request checks the broker's current approval, including existing sessions.
- Suspending a broker blocks further dashboard/API use; reactivation requires admin review.
- Brokers cannot read or change another broker's listings, leads, meetings, import
  jobs, image management or document management endpoints.
- Broker messaging commands require an approved active broker phone and run under
  that broker's ownership scope. Optional channel accounts still need configuration.
- Leads for selected listings go to that listing's approved owner. Meetings retain
  broker ownership. Two brokers can receive separate leads for the same buyer.
- Suspension blocks broker access; it does not automatically remove published
  properties. Admin can manage existing listings from the console.

Property images/documents are public listing assets. Do not upload identity
proofs to those buckets. A verification reference is plain text, not a private
identity-document upload facility.

Existing legacy profiles do not become approved automatically. Their brokers
must apply for individual accounts. Listings without an identifiable existing
owner stay unassigned; assign them deliberately rather than claiming another
broker's inventory. The legacy `scripts/fix_broker.py` only prints this workflow.

## Verify

```powershell
.\.venv\Scripts\python.exe scripts/verify_services.py --database-only
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

Database verification checks nine tables and the property-search RPC without
sending notifications. Automated broker tests use isolated fake accounts and
database adapters; they do not create public listings or contact real people.

## Record a completed purchase or rental

Run `supabase/migrations/008_customer_property_transactions.sql` after 007.
In My Listings, choose **Record purchase/rental** for the broker's own property.
Enter the customer's exact ApnaGhar sign-in email, purchase or rental type and
completion date. Confirm only after the agreement is complete and the customer's
identity/email have been checked. The customer must already have an account.

The server checks ownership and broker approval. An atomic database operation
records the account-linked transaction and marks the listing sold or rented.
Retries of the same completion return the existing record. It does not process
payments, create agreements or approve property submissions.

The customer sees the home at `/my-properties`; an empty account sees a Browse
button. Favourites stay in Saved. Visits, saved listings, won pipeline stages and
manually changing listing status do not automatically become completed purchases.
Existing deals require deliberate recording; no historical purchases are invented.
A public listing snapshot is retained if the listing is deleted later. Asset URLs
may stop working after their files are removed; the record still shows its details.
Transactions cannot be edited by customers. Contact the administrator to correct
an erroneous record; cancellation/refund workflows are outside this feature.

## Admin Hub dashboard

The admin workspace has a shared navbar and three separate pages:

- `/admin`: compact Overview with key property totals, exact pending/approved
  broker counts and links to the detailed workspaces.
- `/admin/properties`: listing availability, sale/rental purpose, completed-deal
  records and the locality breakdown.
- `/admin/brokers/manage`: broker status cards, search, verification details,
  review history and approval/rejection/suspension/reactivation controls.

Each page loads only its own UI and data. The account menu shows the administrator
name and sign-out action. It does not link to broker or customer consoles.

Approval/reactivation requires the administrator to confirm identity and contact
verification in the review dialog. Optional notes are stored in the existing
review audit table. Counts/search in the broker directory cover the 500 most
recent profiles, with a notice if more exist. Home pending/approved totals use
exact database counts across all profiles. No new migration is needed.

### Property overview

The admin dashboard also shows all Patna listing records, available listings,
sold listings, rented-out listings, booked listings and off-market records.
Available-to-buy/rent figures use the listing's transaction purpose; missing or
unrecognised purposes stay unspecified rather than being assumed sales.

Completed purchases/rentals come from `property_transactions` and are shown
separately from current listing statuses. Records for deleted listings remain in
completed-deal totals when their retained snapshot is in Patna. Locality totals
use current property records, grouping case/whitespace variants and showing
missing areas explicitly. Queries paginate through all matching records rather
than stopping at the API's default row limit. No new migration is required.

### Application visibility and duplicate details

A successful application returns HTTP 201 with an application reference and creates
one pending, inactive profile. Reusing an existing broker email or phone returns
HTTP 409: no new application is submitted and an existing approval is preserved.
Approved brokers should sign in rather than apply again. New brokers need their
own unique email and phone.

The admin Overview and Brokers pages refresh on focus/visibility changes and
successful same-browser application/review events. While visible, they also check
for updates every 30 seconds. Broker lists do not refresh while a review dialog
is open or being submitted. Active search/status filters are preserved; choose
Pending to view new applications.
