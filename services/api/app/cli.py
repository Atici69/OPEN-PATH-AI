"""Küçük yönetim komutları.

Kullanım:
    python -m app.cli promote-admin kisi@example.com
"""

from __future__ import annotations

import argparse
import asyncio
import sys

from sqlalchemy import select

from app.core.db import SessionLocal
from app.models import User

ROLES = ("user", "org_staff", "org_admin", "city_admin", "platform_admin")


async def set_role(email: str, role: str) -> int:
    async with SessionLocal() as session:
        user = await session.scalar(select(User).where(User.email == email.strip().lower()))
        if user is None:
            print(f"Kullanıcı bulunamadı: {email}")
            return 1
        if user.deleted_at is not None:
            print("Hesap silinmiş.")
            return 1
        user.role = role
        await session.commit()
        print(f"{user.email} → {role}")
        return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="OPEN PATH AI yönetim komutları")
    sub = parser.add_subparsers(dest="command", required=True)

    promote = sub.add_parser("promote-admin", help="Kullanıcıya platform_admin rolü ver")
    promote.add_argument("email")

    args = parser.parse_args()
    if args.command == "promote-admin":
        sys.exit(asyncio.run(set_role(args.email, "platform_admin")))


if __name__ == "__main__":
    main()
