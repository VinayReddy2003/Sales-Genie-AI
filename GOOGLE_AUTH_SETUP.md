# SalesGenie AI — Google Authentication Setup

## 1. Features

- Existing username and password authentication
- Google Sign-In
- Administrator-controlled access approval
- Pending, approved, rejected and revoked access
- Google user profile integration
- Role-based access control
- Session invalidation after access revocation

## 2. Install Dependencies

Create and activate a Python virtual environment.

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt

## 3. Google Cloud Configuration

1. Create or select a Google Cloud project.
2. Configure the Google Auth Platform.
3. Configure the OAuth consent screen.
4. Create a Web Application OAuth client.
5. Add the authorized redirect URI:

    http://localhost:8000/api/auth/google/callback

6. Add authorized test users if the OAuth application
   is in testing mode.

## 4. Environment Configuration

Create or update the local .env file using .env.example
as a reference.

    GOOGLE_CLIENT_ID=your_client_id
    GOOGLE_CLIENT_SECRET=your_client_secret
    GOOGLE_REDIRECT_URI=http://localhost:8000/api/auth/google/callback
    GOOGLE_FRONTEND_URL=http://localhost:8501

Never commit actual credentials or the .env file.

## 5. Backend Setup

Configure a local database and authentication secret.

    export DATABASE_URL="sqlite:///$PWD/salesgenie.db"
    export HUBSPOT_DATABASE_URL="sqlite:///$PWD/hubspot.db"
    export SALESGENIE_JWT_SECRET="$(python -c 'import secrets; print(secrets.token_hex(32))')"
    export CRM_LIVE_SYNC_ENABLED=false
    export LLM_PROVIDER=mock

Apply database migrations.

    python -m alembic upgrade head

Create an administrator if one does not already exist.

    python -m app.auth_seed admin admin

Enter a strong password when prompted.

Start the backend.

    python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log

## 6. Frontend Setup

Open a separate terminal in the project directory.

    source .venv/bin/activate
    export PYTHONPATH="$PWD"
    export SALES_API_URL="http://127.0.0.1:8000"
    python -m streamlit run frontend/Home.py --server.port 8501

Open http://localhost:8501 in your browser.

## 7. Google Sign-In Workflow

1. Select Continue with Google.
2. Choose an authorized Google account.
3. New users enter pending approval status.
4. Sign in as an administrator.
5. Open Access Management.
6. Approve or reject the access request.
7. Approved users can sign in again.

Google users receive the Sales User role by default.

## 8. Administrator Controls

- Approve: Grant application access.
- Reject: Deny a pending request.
- Revoke: Disable access and invalidate sessions.
- Approve again: Restore previously denied access.

## 9. Security

- Google identity verification
- Verified email requirement
- OAuth state and nonce validation
- PKCE protection
- Expiring, single-use login handoff
- Role-based backend authorization
- Session revocation
- Local credential protection

## 10. Testing

Run backend regression tests:

    python -m pytest tests/ -q

Development validation: 182 backend tests passed.

## 11. Troubleshooting

Redirect URI mismatch:
Verify the exact callback URI in Google Cloud and .env.

Access blocked by Google:
Check the OAuth audience and authorized test users.

Pending approval:
Ask the application administrator to approve access.

Google Sign-In not configured:
Verify local OAuth credentials and restart the backend.

## 12. Deployment Notes

This configuration supports localhost development.

Each independent local database maintains its own users
and access approvals.

Centralized access management requires a shared backend
and database.

Production deployment requires HTTPS, secure credentials,
appropriate OAuth configuration and additional validation.

Full Playwright regression and production deployment
validation remain outstanding.
