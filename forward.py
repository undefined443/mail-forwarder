#!/usr/bin/python3
"""Forward new mailbox messages to a configured destination."""

import imaplib
import logging
import os
import smtplib
import ssl
import time
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)
STATE_DIR = (
    Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state"))
    / "mail-forwarder"
)
STATE_PATH = STATE_DIR / "last_uid"
INFLIGHT_PATH = STATE_DIR / "inflight_uid"


def write_atomic(path, value):
    """Write a small state value atomically."""
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(str(value), encoding="ascii")
    os.replace(temporary, path)


def connect_mailbox():
    """Connect and select the source inbox."""
    client = imaplib.IMAP4_SSL(os.environ["IMAP_HOST"], int(os.environ["IMAP_PORT"]))
    client.login(os.environ["MAIL_USER"], os.environ["MAIL_PASSWORD"])
    client.select("INBOX")
    return client


def wait_for_manual_reconciliation(uid):
    """Stop automatic delivery when SMTP acceptance is uncertain."""
    logger.critical(
        "UID %s has an uncertain SMTP outcome; automatic forwarding is paused",
        uid,
    )
    while True:
        time.sleep(3600)


def main():
    """Forward messages with UIDs newer than the durable checkpoint."""
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not STATE_PATH.exists():
        client = connect_mailbox()
        _, data = client.uid("search", None, "ALL")
        initial_uid = max((int(value) for value in data[0].split()), default=0)
        write_atomic(STATE_PATH, initial_uid)
        client.logout()

    while True:
        last_uid = int(STATE_PATH.read_text(encoding="ascii"))
        if INFLIGHT_PATH.exists():
            inflight_uid = int(INFLIGHT_PATH.read_text(encoding="ascii"))
            if inflight_uid <= last_uid:
                INFLIGHT_PATH.unlink()
            else:
                wait_for_manual_reconciliation(inflight_uid)

        client = connect_mailbox()
        _, data = client.uid("search", None, "ALL")
        new_uids = [int(value) for value in data[0].split() if int(value) > last_uid]
        for uid in new_uids:
            uid_bytes = str(uid).encode("ascii")
            _, fetched = client.uid("fetch", uid_bytes, "(BODY.PEEK[])")
            raw = next(part[1] for part in fetched if isinstance(part, tuple))
            write_atomic(INFLIGHT_PATH, uid)
            try:
                with smtplib.SMTP_SSL(
                    os.environ["SMTP_HOST"],
                    int(os.environ["SMTP_PORT"]),
                    context=ssl.create_default_context(),
                ) as smtp:
                    smtp.login(os.environ["MAIL_USER"], os.environ["MAIL_PASSWORD"])
                    smtp.sendmail(os.environ["MAIL_USER"], [os.environ["MAIL_TO"]], raw)
            except smtplib.SMTPRecipientsRefused as error:
                INFLIGHT_PATH.unlink()
                logger.error("SMTP rejected UID %s: %s", uid, error)
                break
            except (smtplib.SMTPException, OSError):
                logger.exception("SMTP outcome for UID %s is uncertain", uid)
                wait_for_manual_reconciliation(uid)

            client.uid("store", uid_bytes, "+FLAGS", r"(\Seen)")
            write_atomic(STATE_PATH, uid)
            INFLIGHT_PATH.unlink()
            logger.info("Forwarded UID %s successfully", uid)

        client.logout()
        time.sleep(300 if new_uids else 60)


if __name__ == "__main__":
    main()
