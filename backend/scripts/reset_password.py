"""Reset one user's password from the server's command line.

    python -m scripts.reset_password someone@example.in            # prints a new temporary password
    python -m scripts.reset_password someone@example.in --password "new secret"

Why a script and not a web page: this version sends no e-mail or SMS, so a
self-service "reset" link has no safe way to prove who is asking. Whoever can
run this already has shell access to the server (the Reweave admin), and
checks the person's identity first, e.g. by calling the phone on the account.
The web app's /forgot-password page tells users to contact the admin.
"""

import argparse
import secrets
import sys

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import User


def reset_password(db: Session, email: str, new_password: str | None = None) -> str:
    """Sets the password and returns it. Raises LookupError for an unknown e-mail."""
    user = db.scalar(select(User).where(func.lower(User.email) == email.strip().lower()))
    if user is None:
        raise LookupError(f"No account with the e-mail {email!r}.")
    password = new_password or secrets.token_urlsafe(9)  # 12 characters, easy to read out
    if len(password) < 6 or len(password.encode()) > 72:
        raise ValueError("The password must be 6 to 72 bytes long.")
    user.password_hash = hash_password(password)
    db.commit()
    return password


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("email")
    parser.add_argument("--password", help="set this password instead of a random temporary one")
    args = parser.parse_args()
    with SessionLocal() as db:
        try:
            password = reset_password(db, args.email, args.password)
        except (LookupError, ValueError) as exc:
            print(exc, file=sys.stderr)
            return 1
    print(f"Password for {args.email} is now: {password}")
    print("Give it to them privately and ask them to keep it safe.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
