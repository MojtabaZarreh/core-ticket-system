import argparse
import asyncio
import sys
from getpass import getpass
from database.session import AsyncSessionLocal, engine
from repositories.user_repository import UserRepository
from schemas.user import UserCreateSchema

async def create_superuser(data: UserCreateSchema) -> bool:
    engine.echo = False
    try:
        async with AsyncSessionLocal() as db:
            return await UserRepository.create_initial_superuser(db=db, data=data) is not None
    finally:
        await engine.dispose()


async def grant_global_ticket_access(username: str) -> bool:
    engine.echo = False
    try:
        async with AsyncSessionLocal() as db:
            return await UserRepository.grant_global_ticket_access(db=db, username=username)
    finally:
        await engine.dispose()


def main() -> int:
    parser = argparse.ArgumentParser(description="Set up the initial ticket administrator.")
    parser.add_argument(
        "--grant-global-ticket-access",
        metavar="USERNAME",
        help="Grant access to all tickets to an existing active administrator.",
    )
    args = parser.parse_args()
    if args.grant_global_ticket_access is not None:
        if not asyncio.run(grant_global_ticket_access(args.grant_global_ticket_access)):
            print("No active administrator found for that username.", file=sys.stderr)
            return 1
        print("Global ticket access granted.")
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

        data = UserCreateSchema(
            username=username, email=email, phone=phone, full_name=full_name or None, password=password
        )
        created = asyncio.run(create_superuser(data))
    except (EOFError, KeyboardInterrupt):
        print("\nSuperuser setup cancelled.", file=sys.stderr)
        return 1

    if not created:
        print("Initial administrator setup requires that no administrator exists.", file=sys.stderr)
        return 1

    print(f"Superuser {username} created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
