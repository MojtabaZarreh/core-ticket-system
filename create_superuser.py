import argparse
import asyncio
import sys
from getpass import getpass

from sqlalchemy.exc import IntegrityError
from database.session import AsyncSessionLocal, engine
from repositories.user_repository import UserRepository
from schemas.user import InitialSuperuserSchema

async def create_superuser(data: InitialSuperuserSchema) -> bool:
    try:
        async with AsyncSessionLocal() as db:
            return await UserRepository.create_initial_superuser(db=db, data=data) is not None
    finally:
        await engine.dispose()


async def promote_admin(username: str) -> bool:
    try:
        async with AsyncSessionLocal() as db:
            return await UserRepository.promote_admin(db=db, username=username)
    finally:
        await engine.dispose()


def main() -> int:
    parser = argparse.ArgumentParser(description="Create or promote a ticket superuser.")
    parser.add_argument("--promote-admin", metavar="USERNAME", help="Promote an existing active admin.")
    args = parser.parse_args()
    if args.promote_admin is not None:
        if not asyncio.run(promote_admin(args.promote_admin)):
            print("No active admin found for that username.", file=sys.stderr)
            return 1
        print("Superuser access granted.")
        return 0

    try:
        username = input("Username: ").strip()
        email = input("Email: ").strip()
        phone = input("Phone: ").strip()
        full_name = input("Full name (optional): ").strip()
        if not (username and email and phone):
            print("Username, email, and phone are required.", file=sys.stderr)
            return 1
        if len(username) > 50 or len(email) > 100 or len(phone) > 20 or len(full_name) > 100:
            print("One or more fields exceed their maximum length.", file=sys.stderr)
            return 1

        password = getpass("Password: ")
        if not password or password != getpass("Confirm password: "):
            print("Passwords must be non-empty and match.", file=sys.stderr)
            return 1

        if len(password) > 1024:
            print("Password exceeds its maximum length.", file=sys.stderr)
            return 1

        data = InitialSuperuserSchema(
            username=username, email=email, phone=phone, full_name=full_name or None, password=password
        )
        created = asyncio.run(create_superuser(data))
    except IntegrityError:
        print("Username, email or phone already exists.", file=sys.stderr)
        return 1
    except (EOFError, KeyboardInterrupt):
        print("\nSuperuser setup cancelled.", file=sys.stderr)
        return 1

    if not created:
        print("An administrator already exists. Use --promote-admin for an existing account.", file=sys.stderr)
        return 1

    print(f"Superuser {username} created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
