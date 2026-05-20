"""
CLI entry point for InboxOps.

Usage:
    python -m app.cli process <email_id>
    python -m app.cli list [--status pending|processed|failed]
    python -m app.cli report <email_id>
    python -m app.cli seed
    python -m app.cli sync
    python -m app.cli worker
"""

import argparse
import sys

from sqlmodel import Session, select

from app.agents.pipeline import EmailPipeline
from app.core.logging import setup_logging
from app.db.engine import create_tables, engine
from app.models.email import Email, EmailStatus
from app.services.reporter import ReporterService


def cmd_process(args):
    with Session(engine) as session:
        email = session.get(Email, args.email_id)
        if not email:
            print(f"Email {args.email_id} not found")
            sys.exit(1)

        pipeline = EmailPipeline(session)
        result = pipeline.process(email)
        print(f"Processed email {result.email_id}")
        print(f"  Category: {result.category} ({result.confidence:.0%})")
        print(f"  Priority: {result.priority_score}")
        print(f"  Actions: {', '.join(result.actions_planned)}")
        if result.approval_required:
            print("  ** Some actions require approval **")


def cmd_list(args):
    with Session(engine) as session:
        query = select(Email).order_by(Email.ingested_at.desc()).limit(args.limit)
        if args.status:
            query = query.where(Email.status == EmailStatus(args.status))
        emails = session.exec(query).all()

        if not emails:
            print("No emails found.")
            return

        print(f"{'ID':<6} {'Status':<12} {'Sender':<30} {'Subject':<40}")
        print("-" * 90)
        for e in emails:
            status = e.status.value if hasattr(e.status, 'value') else str(e.status)
            print(f"{e.id:<6} {status:<12} {e.sender[:28]:<30} {e.subject[:38]:<40}")


def cmd_report(args):
    with Session(engine) as session:
        reporter = ReporterService(session)
        report = reporter.build_email_report(args.email_id)
        print(reporter.to_markdown(report))


def cmd_seed(_args):
    from scripts.seed import seed_database
    seed_database()
    print("Seed data loaded.")


def cmd_sync(_args):
    from app.workers.scheduler import sync_gmail_inbox
    sync_gmail_inbox()
    print("Gmail sync complete.")


def cmd_worker(_args):
    from app.workers.scheduler import run_scheduler
    run_scheduler()


def main():
    setup_logging()
    create_tables()

    parser = argparse.ArgumentParser(prog="inboxops", description="InboxOps CLI")
    sub = parser.add_subparsers(dest="command")

    p_process = sub.add_parser("process", help="Process a specific email")
    p_process.add_argument("email_id", type=int)

    p_list = sub.add_parser("list", help="List emails")
    p_list.add_argument("--status", choices=["pending", "processing", "processed", "failed"])
    p_list.add_argument("--limit", type=int, default=20)

    p_report = sub.add_parser("report", help="Show report for an email")
    p_report.add_argument("email_id", type=int)

    sub.add_parser("seed", help="Load sample emails into the database")
    sub.add_parser("sync", help="Sync emails from Gmail")
    sub.add_parser("worker", help="Start the background worker")

    args = parser.parse_args()

    commands = {
        "process": cmd_process,
        "list": cmd_list,
        "report": cmd_report,
        "seed": cmd_seed,
        "sync": cmd_sync,
        "worker": cmd_worker,
    }

    if args.command in commands:
        commands[args.command](args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
