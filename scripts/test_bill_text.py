#!/usr/bin/env python3
"""Offline checks for bill_text: the newest version wins, and a pre-extracted
file for an earlier, different bill (gutted and refilled) is recognised as
stale. Run: python3 scripts/test_bill_text.py"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bill_text  # noqa: E402

# California's SB 259 as govbot records it: a navigation page without a date,
# the introduced text, nine amendments, the August 2026 gut-and-amend, the
# enrolled version.
SB259 = {
    "identifier": "SB 259",
    "title": "Elections: vote by mail ballots.",
    "versions": [
        {"note": "SB259", "links": [{"url": "http://leginfo.legislature.ca.gov/faces/billNavClient.xhtml?bill_id=202520260SB259", "media_type": "text/html"}]},
        {"date": "2025-02-03", "note": "02/03/25 - Introduced", "links": [{"url": "https://leginfo.legislature.ca.gov/faces/billPdf.xhtml?bill_id=202520260SB259&version=20250SB25999INT", "media_type": "application/pdf"}]},
        {"date": "2025-09-09", "note": "09/09/25 - Amended Assembly", "links": [{"url": "https://leginfo.legislature.ca.gov/faces/billPdf.xhtml?bill_id=202520260SB259&version=20250SB25991AMD", "media_type": "application/pdf"}]},
        {"date": "2026-08-20", "note": "08/20/26 - Amended Assembly", "links": [{"url": "https://leginfo.legislature.ca.gov/faces/billPdf.xhtml?bill_id=202520260SB259&version=20250SB25990AMD", "media_type": "application/pdf"}]},
        {"date": "2026-08-30", "note": "08/30/26 - Enrolled", "links": [{"url": "https://leginfo.legislature.ca.gov/faces/billPdf.xhtml?bill_id=202520260SB259&version=20250SB25989ENR", "media_type": "application/pdf"}]},
    ],
}
STALE_HEADER = ("Title: Bill Text - SB-259 Fair Online Pricing Act.\nOfficial Title: \n"
                "Source: versions - SB259\nMedia Type: text/html\n\n" + "=" * 80 + "\n\n"
                "Bill Text - SB-259 Fair Online Pricing Act. This bill, the Fair Online Pricing Act, would prohibit a price offered to a consumer through the consumer's online device from being generated based on certain input data. " * 3)
FRESH_HEADER = ("Title: Bill Text - SB-259 Elections: vote by mail ballots.\nOfficial Title: \n"
                "Source: versions - SB259\nMedia Type: text/html\n\n" + "=" * 80 + "\n\n"
                "Existing law makes it a misdemeanor for any person having charge of a completed vote by mail ballot to interfere with its return. " * 3)


def check(name: str, ok: bool) -> None:
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        sys.exit(1)


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        bill = Path(tmp) / "bills" / "SB259"
        (bill / "files").mkdir(parents=True)
        (bill / "metadata.json").write_text(json.dumps(SB259), encoding="utf-8")

        # The newest version's PDF, not the undated nav page nor the introduced text.
        link = bill_text.find_document_link(bill / "metadata.json")
        check("newest version wins", link == (SB259["versions"][-1]["links"][0]["url"], "application/pdf"))

        # A file from before the gut-and-amend is stale; one matching the title is not.
        check("old title is stale", bill_text.extracted_text_is_stale(STALE_HEADER, SB259["title"]))
        check("current title is not stale", not bill_text.extracted_text_is_stale(FRESH_HEADER, SB259["title"]))
        check("no header is never stale", not bill_text.extracted_text_is_stale("just some text", SB259["title"]))
        check("an ordinary amendment keeps the file",
              not bill_text.extracted_text_is_stale("Title: Bill Text - SB-259 Elections: vote by mail ballots, signature verification.\n\nx", SB259["title"]))

        # End to end, offline: a stale file is skipped (the download path then runs;
        # with no network the result is abstract-only, never the stale text).
        (bill / "files" / "billNavClient_SB259_extracted.txt").write_text(STALE_HEADER, encoding="utf-8")
        bill_text._run_memo.clear()
        bill_text._download = lambda url: None  # no network in the test
        text, reason = bill_text.extract_bill_text_verbose("x-legislation/bills/SB259/metadata.json", root=Path(tmp))
        check("stale file is not used", text is None and reason == "download-failed")

        # A matching file is used as before.
        (bill / "files" / "billNavClient_SB259_extracted.txt").write_text(FRESH_HEADER, encoding="utf-8")
        bill_text._run_memo.clear()
        text, reason = bill_text.extract_bill_text_verbose("x-legislation/bills/SB259/metadata.json", root=Path(tmp))
        check("fresh file is used", reason == "ok-extracted-file" and text is not None and "vote by mail" in text)
    # North Carolina's SB 177 (Dec 2026): a budget bill whose record lists an adopted
    # floor amendment as its last "version", and whose saved texts are one file per
    # version plus the amendment's. The bill's newest text wins, never the amendment.
    with tempfile.TemporaryDirectory() as tmp:
        bill = Path(tmp) / "bills" / "SB177"
        (bill / "files").mkdir(parents=True)
        meta = {"identifier": "SB 177", "title": "Various Budget Corrections and Revisions.", "versions": [
            {"note": "Filed", "links": [{"url": "https://www.ncleg.gov/Sessions/2025/Bills/Senate/PDF/S177v0.pdf", "media_type": "application/pdf"}]},
            {"note": "SL 2026-65", "links": [{"url": "https://www.ncleg.gov/Sessions/2025/Bills/Senate/PDF/S177v5.pdf", "media_type": "application/pdf"}]},
            {"note": "Adopted Amendment A1: AMT-69-V-3", "links": [{"url": "https://webservices.ncleg.gov/ViewBillDocument/2025/7066/0/S177-AMT-69-V-3", "media_type": "application/pdf"}]},
        ]}
        (bill / "metadata.json").write_text(json.dumps(meta), encoding="utf-8")
        link = bill_text.find_document_link(bill / "metadata.json")
        check("an adopted amendment listed as a version isn't the bill's text", link[0].endswith("S177v5.pdf"))
        only_amt = dict(meta, versions=meta["versions"][2:])
        (bill / "metadata.json").write_text(json.dumps(only_amt), encoding="utf-8")
        check("...unless it's the only version with a link", bill_text.find_document_link(bill / "metadata.json")[0].endswith("AMT-69-V-3"))
        for name in ["S177v0_Filed_extracted.txt", "S177v5_SL_2026_65_extracted.txt",
                     "bill_content_A1_AMT_69_V_3_extracted.txt", "bill_content_Adopted_Amendment_A1_AMT_69_V_3_extracted.txt"]:
            (bill / "files" / name).write_text("Title: \nOfficial Title: \n\nx", encoding="utf-8")
        check("the newest numbered version's saved text is picked",
              bill_text.find_extracted_text_file(bill / "metadata.json").name == "S177v5_SL_2026_65_extracted.txt")
        check("an empty Title: line isn't read as a different bill",
              not bill_text.extracted_text_is_stale("Title: \nOfficial Title: \n\nx", meta["title"]))

    # The posters' amendment-sheet guard knows North Carolina's form.
    import os
    os.environ.setdefault("BOT_TOPIC", "healthcare")
    import post_to_bluesky as p  # noqa: E402
    nc_sheet = ("ADOPTED\nNORTH CAROLINA GENERAL ASSEMBLY\nAMENDMENT\nSenate Bill 177\n\nA1\n\n"
                "AMENDMENT NO. __________\n(to be filled in by\nPrincipal Clerk)\n\n"
                "Representative Blackwell\n\nmoves to amend the bill on page 3, lines 7-12, by rewriting the lines to read:\n")
    check("North Carolina amendment sheet is recognised", p._is_amendment_doc(nc_sheet))
    check("a bill body isn't", not p._is_amendment_doc("GENERAL ASSEMBLY OF NORTH CAROLINA\nSESSION 2025\nSESSION LAW 2026-65\nSENATE BILL 177\n" + "AN ACT TO MAKE VARIOUS BUDGET CORRECTIONS. " * 200))
    print("all good")


if __name__ == "__main__":
    main()
