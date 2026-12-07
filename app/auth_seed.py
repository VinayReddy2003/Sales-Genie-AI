"""Create accounts locally. Passwords are entered privately, never in code."""
import argparse
import getpass
import re
from sqlalchemy import select
from app.auth import passwords
from app.auth_models import AuthUser
from app.database import SessionLocal, get_engine

parser = argparse.ArgumentParser()
parser.add_argument('username')
parser.add_argument('role', choices=['admin', 'sales'])
args = parser.parse_args()
name = args.username.strip().lower()
if not re.fullmatch(r'[a-z0-9_.-]{3,64}', name):
    raise SystemExit('Use 3–64 letters, digits, dots, underscores or hyphens.')
pw = getpass.getpass('Choose a password (at least 12 characters): ')
if not 12 <= len(pw) <= 256 or pw != getpass.getpass('Confirm password: '):
    raise SystemExit('Passwords do not match or length is invalid. No account created.')
with SessionLocal(bind=get_engine()) as db:
    if db.scalar(select(AuthUser).where(AuthUser.username == name)):
        raise SystemExit('Account already exists; no changes made.')
    db.add(AuthUser(username=name, password_hash=passwords.hash(pw), role=args.role, active=True))
    db.commit()
print(f'Created {name} ({args.role}).')
