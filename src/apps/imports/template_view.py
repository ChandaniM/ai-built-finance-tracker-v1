"""Generic bank CSV template content (T-037, RQ-9). OWNER: Track B.

The downloadable file is the header row only: no example data, so nothing can be imported by
accident. The documented columns below feed both the file and the help page."""

HEADERS = ["Date", "Description", "Debit", "Credit"]

# (column, required, what to put there, example shown on the help page only)
COLUMN_HELP = [
    ("Date", True, "The transaction date as dd/mm/yyyy.", "01/10/2026"),
    ("Description", True, "Who or what the money moved for. Free text.", "SALARY ACME LTD"),
    ("Debit", False, "Money that left your account. Leave empty on a credit row.", "1450.75"),
    ("Credit", False, "Money that came in. Leave empty on a debit row.", "85000.00"),
]
RULES = [
    "Each row needs exactly one of Debit or Credit, above zero.",
    "Amounts are plain numbers; commas, a rupee sign and Rs are accepted.",
    "Credits count as income (salary, refunds and bank interest too). Debits count as spending.",
    "In the preview you can mark a row as a transfer between your own accounts "
    "or as an investment, so it is left out of spending.",
    "Keep it under 10 MB and 20,000 rows. Save as CSV or XLSX.",
]
FILENAME = "bank-statement-template.csv"


def template_csv() -> str:
    return ",".join(HEADERS) + "\r\n"
