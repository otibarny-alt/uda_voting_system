# UDA voting and verification training services

Create separate private source repositories and separate Render web services
named uda-voting-training and uda-verification-training (or other uda-prefixed
names). Start from the existing voting and verification application trees
with their normal templates, dependencies and static assets. The voting
app.py here is derived from UDA_Admin_Data_Files_Ready_To_Deploy.zip.
The verification app.py is derived from
ODM_Entrance_Verification_Lookup_and_Approval_Fix.zip. Apply the two files
under each matching folder as a pair. Compare app.py to your deployed
revision first if it contains later changes. Keep the existing services
serving ODM during testing. Do not copy production credential CSVs, SQLite
files or secrets into the UDA repositories.

## Required Render settings

| Setting | Voting service | Verification service |
|---|---|---|
| Runtime | Python | Python |
| Build | pip install -r requirements.txt | pip install -r requirements.txt |
| Start | gunicorn app:app --workers 1 --threads 4 --timeout 120 | gunicorn app:app --workers 1 --threads 4 --timeout 120 |
| Health Check Path | /healthz | /health |
| ELECTION_ID | UDA_INTERNAL_NOMINATIONS_TRAINING | UDA_INTERNAL_NOMINATIONS_TRAINING |
| VOTING_DATABASE_URL | Dedicated PostgreSQL database named uda_training or uda_training_* | |
| VERIFICATION_DATABASE_URL | | Same dedicated operational database as voting |
| MASTER_REGISTER_DATABASE_URL | Shared staging voter register connection | Same staging voter register connection |
| VOTER_VERIFICATION_BASE_URL | HTTPS URL of UDA verification | |
| VOTING_SYSTEM_BASE_URL | | HTTPS URL of UDA voting |
| VOTING_SIMULATION_ADMIN_URL | | UDA voting URL plus /uda/admin/data-files |
| PARTY_BRANDING_API_URL | | UDA voting URL plus /api/party-branding |
| MAIN_NAVIGATION_DASHBOARD_URL | UDA launcher URL | UDA launcher URL |
| COUNTY_MAIN_FILENAME | county_main_uda.csv | |
| DATA_UPLOAD_DIR | Private persistent directory holding county_main_uda.csv | |
| DEMO_DB_PATH | New SQLite file on the UDA voting persistent disk | |
| FLASK_SECRET_KEY | New service-specific secret | Different service-specific secret |
| AGENT_SSO_SECRET | New shared UDA bridge secret | Same UDA bridge secret |
| CANDIDATE_PORTAL_BASE_URL | Staging candidate portal serving the approved UDA slate | |

Configure the existing admin logins separately, along with any required
verification agent sources and report services. Terminal credential lookup
uses the authenticated voting-service bridge. Place the UDA CSV on the
voting service disk, with the same file name as COUNTY_MAIN_FILENAME.
For tests use synthetic voter and candidate records and test terminal
credentials. Use a separate staging candidate portal with UDA selected:
the existing candidate catalogue API may reject UDA while ODM is active.

Run uda_voter_serials.sql on the staging master register with a migration
role. The services need a master-register connection that can read active
voters and uda_voter_serials. Keep the staging operational store separate
from the master register.

## Staging URLs

| Function | Destination |
|---|---|
| Voters / Polling Centre Lookup | UDA voting /voter-polling-center-lookup |
| ID to Serial Lookup | UDA voting /id-serial-lookup |
| Entrance Verification | UDA verification /login |
| Voting Terminal | UDA voting /terminal-login |
| Admin Data Files | UDA voting /uda/admin/data-files |

The UDA launcher settings for these functions are
UDA_POLLING_CENTRE_LOOKUP_URL, UDA_SERIAL_LOOKUP_URL, UDA_VERIFICATION_URL,
and UDA_VOTING_URL respectively. Use the staging URLs only in a test launcher.
Verify the ID lookup returns the UDA-prefixed voter serial, the verification
and voting terminals accept that serial, and an ODM serial does not resolve.
Check paired terminal recovery, station restriction, paper admission, and
report generation before rollout.

These builds are for training. Cross-party vote prevention still requires
one atomic participation claim used by both ODM and UDA for both electronic
and paper admission, including reconciliation of previous participation.
Candidate API independence, complete artifact branding, and live integration
testing are also pending. Connecting both services to a shared voters table
does not by itself prevent cross-party voting.
