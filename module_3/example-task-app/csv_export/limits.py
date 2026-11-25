"""Row-limit enforcement helper for the CSV export module.

Grounding for the values/codes below (see decision entry recorded in
persistent storage for full citations):

- feature-csv-export.md describes a streaming writer that processes the
  task set in batches of 500 records and keeps memory flat "regardless of
  how many tasks are exported" -- i.e. the export architecture itself
  defines no hard row ceiling. The reference corpus does not document an
  export-specific row cap.
- feature-csv-import.md documents a concrete limit for the sibling CSV
  import feature: "a maximum file size of 10 MB and a maximum row count
  of 5,000 tasks per import operation." In the absence of an export-
  specific number, we reuse that 5,000-row figure here for consistency
  between the import and export limits, rather than inventing an
  unrelated value.
- error-codes.md ("Export Error Code Reference") enumerates
  E_EXPORT_400/403/404/417/500/503, none of which describes exceeding a
  row/size limit (E_EXPORT_417 is explicitly scoped to empty filters,
  missing templates, or bad column mappings, not size limits). Since no
  matching code exists in the corpus, we extend the document's existing
  convention of mirroring HTTP status codes by introducing E_EXPORT_413,
  the standard HTTP status for "Payload Too Large".
"""

import os

# See module docstring: borrowed from the CSV import feature's documented
# limit (feature-csv-import.md) because the export feature doc does not
# define its own row cap.
DEFAULT_EXPORT_ROW_LIMIT = 5000

# Environment variable name used to override the default at deploy time.
EXPORT_ROW_LIMIT_ENV_VAR = "EXPORT_ROW_LIMIT"


class ExportLimitExceeded(Exception):
    """Raised when a dataset queued for CSV export exceeds the configured
    maximum row limit.

    Uses error code E_EXPORT_413 (see module docstring for why this code
    was introduced; it is not present verbatim in error-codes.md).
    """

    code = "E_EXPORT_413"

    def __init__(self, row_count, row_limit):
        self.row_count = row_count
        self.row_limit = row_limit
        message = (
            f"{self.code}: export dataset has {row_count} rows, which "
            f"exceeds the configured maximum of {row_limit} rows."
        )
        super().__init__(message)


def get_export_row_limit(row_count=None):
    """Return the configured maximum number of rows allowed in a single
    CSV export.

    The limit defaults to DEFAULT_EXPORT_ROW_LIMIT and can be overridden
    via the EXPORT_ROW_LIMIT environment variable.

    If row_count is provided and exceeds the configured limit, raises
    ExportLimitExceeded instead of returning normally.
    """
    limit = int(os.environ.get(EXPORT_ROW_LIMIT_ENV_VAR, DEFAULT_EXPORT_ROW_LIMIT))
    if row_count is not None and row_count > limit:
        raise ExportLimitExceeded(row_count, limit)
    return limit
