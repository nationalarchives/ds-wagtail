# Record data

To fetch data from the Client API during development, a valid Rosetta API URL
needs to be added to `.env` (`ROSETTA_API_URL`). This will allow your container
to fetch the external data required to render explorer result and details
pages.

This feature is currently only used by the `RecordField` and `RecordChooserBlock`. Both present a record picker: editors look up an IAID (e.g. `C123`) or search by catalogue reference (e.g. `WO 1/2`), then select the matching record. Reference searches use Rosetta's `referenceNumber` filter, not free-text search; matching behaviour depends on Rosetta. The IAID of the selected record is stored.

On save, the IAID is validated against the Rosetta API, so values that are not real records are rejected. The picker is backed by an admin-only JSON endpoint (`ciim_record_search`, at `/admin/ciim/record-search/?q=...`). Existing values are not re-validated until the page or block is next saved.
