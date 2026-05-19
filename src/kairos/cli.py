"""KAIROS CLI — `kairos profile <addr>` / `kairos bio <addr>` / `kairos serve`."""
from __future__ import annotations
import argparse
import asyncio
import json
import os
import sys

from kairos import __version__
from kairos.biography import generate_biography
from kairos.profile import build_profile


def _load_dotenv():
    env_path = os.path.join(os.getcwd(), ".env")
    if not os.path.exists(env_path):
        return
    try:
        from dotenv import load_dotenv  # type: ignore
        load_dotenv(env_path)
    except ImportError:
        pass


async def _cmd_profile(args):
    profile = await build_profile(args.address, args.chains, tx_limit=args.tx_limit)
    out = json.dumps(profile.to_dict(), indent=2, default=str)
    print(out)


async def _cmd_bio(args):
    profile = await build_profile(args.address, args.chains, tx_limit=args.tx_limit)
    bio = await generate_biography(profile)
    print(bio)


def _cmd_serve(args):
    from kairos.server import serve
    serve()


def main():
    _load_dotenv()
    parser = argparse.ArgumentParser(prog="kairos", description="KAIROS — Onchain Memory & Context Engine")
    parser.add_argument("--version", action="version", version=f"kairos {__version__}")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_prof = sub.add_parser("profile", help="Build a structured wallet profile")
    p_prof.add_argument("address")
    p_prof.add_argument("--chains", nargs="+", default=None)
    p_prof.add_argument("--tx-limit", type=int, default=1000)

    p_bio = sub.add_parser("bio", help="Generate a 2-paragraph wallet biography")
    p_bio.add_argument("address")
    p_bio.add_argument("--chains", nargs="+", default=None)
    p_bio.add_argument("--tx-limit", type=int, default=1000)

    sub.add_parser("serve", help="Run the FastAPI server")

    args = parser.parse_args()

    if args.cmd == "profile":
        asyncio.run(_cmd_profile(args))
    elif args.cmd == "bio":
        asyncio.run(_cmd_bio(args))
    elif args.cmd == "serve":
        _cmd_serve(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
