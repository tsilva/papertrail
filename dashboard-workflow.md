# Monthly reconciliation workflow

Transactions are the primary working surface. The dashboard applies the selected
Paperless-inspired light design to the existing reconciliation workflow; Documents is a supporting
browser. Evidence inspection and decisions stay in Transactions.

Quick status tabs share the transaction status filter and show counts scoped to
the selected month, bank account and search. Documents has quick type tabs whose
counts follow its month and search; its dropdown covers every available type.
Both screens use compact white tables on a pale canvas, mint selected rows and
type accents, and subtle status badges. The preview retains a light page inset.

| Step | Previous UI | Svelte UI | Verification |
| --- | --- | --- | --- |
| 1. Choose a month | Export Folder dropdown | Shared Month selector; default to the latest export month | October and September remain separate |
| 2. Scan all banks | One table per bank statement, account and period | Transactions opens by default; grouped tables for all bank accounts | Two banks, three accounts; same transaction description stays distinguishable |
| 3. Read transaction evidence | Row, date, description, signed amount, rule, status, confidence, files | Dates, descriptions, signed amounts, document counts and status in flat tables; bank/account filter and search | Deposit/payment signs and evidence warnings retained |
| 4. Inspect source files | Click any linked filename, page through preview, inspect Raw JSON | Click a transaction or linked document; one toolbar pager advances through pages, documents and visible rows; View statement opens the statement separately; Document options for original/download/Raw JSON/fullscreen | PDF, spreadsheet, original-file routes and sidecars work |
| 5. Reconcile pairings | Approve current pairing; remove approval; inspect changed evidence | Select a row, inspect its description and amount beneath the document controls, then approve/reject or clear beside those controls; header Undo or U restores the previous decision | Decisions retain existing groundtruth schema and bank ownership |
| 6. Resolve unmatched documents | Unmatched Files list; mark expected; remove expected decision | Documents without a transaction list beneath monthly tables; Mark expected / Expected · undo | Expected-unreconciled decisions persist without changing transaction approvals |
| 7. Export month | Export ZIP | Visible Export month ZIP action for an available export month | Existing scoped ZIP endpoint verified |

Document counts are centered beneath their column heading. Page scrolling preserves the evidence preview's
document scale. Decisions save in click order, with only pending rows disabled;
other rows remain available for review. Successful saves update the row without
a notification bar. Dropdown arrows keep consistent right inset spacing.
Status cells show a clock for To review and check/cross icons for completed
decisions, with tooltips and accessible status names. Labelled Approve/Reject or
Undo controls act on the selected transaction beside the document controls.
The selected description and signed amount appear directly below; narrow screens
keep that summary with the controls above the list. Row decision buttons are
removed. Ordinary status text is omitted; evidence warnings remain visible. The preview
toolbar has one centered pager with document and page counts. Next advances through pages,
linked documents and visible rows, in that order; Previous reverses the sequence
and opens the last page of the preceding document. Moving to another row updates
its highlight and scrolls it into view only when necessary. No footer pager or
duplicate document-title label is shown.

The top bar is split at the list/preview boundary. Compact search, account and
status controls and an icon-only month ZIP download sit above the list. The pager,
zoom and options occupy the right side, freeing the preview of a separate toolbar.
The bar stays visible during scrolling; narrow screens stack its two groups with
a horizontal divider. Fullscreen previews retain their own document controls.

Matched, incomplete and unmatched rows stay visible in the monthly overview.
Needs review is an explicit filter. Reconciliation status and manual approval are
separate: linked evidence does not imply a human approved it. Document links
return to the matching row in Transactions and clear any filters that could hide it.

Statements without reconciliation stay in their bank/account section with their
reported transaction count and a clear explanation. Their originals can still be
previewed. Run the existing CLI reconciliation workflow to generate matches; this
redesign does not change the reconciliation engine or add manual file assignment.
The previous review UI also approved existing pairings rather than editing them.

The light theme, navy text, teal selection/actions, flat dividers, existing brand
asset and Phosphor icons remain. Dense transaction tables can scroll horizontally
inside their own region on a phone; persistent page controls fit the screen.

## Regression checks

Use isolated fictional documents and synthetic approvals for browser checks. Do
not exercise review actions against a real profile merely to test the UI.

From the repository root, run `uv run --frozen --extra dev pytest -q` and
`make regression-golden` for reconciliation changes. Frontend changes also require
`pnpm --dir frontend check`, `pnpm --dir frontend test` and
`pnpm --dir frontend build`; retain the rebuilt bundled assets with the source.
Never refresh golden approvals merely to make a regression pass.

Check month/account/search isolation; signed amounts; missing evidence; statement
previews; and the pager's page → document → visible-row order in both directions.
Exercise approve/reject, both clear actions, Undo, expected-unmatched documents,
and stale-write conflicts against isolated state. Missing evidence must disable
decisions. Inspect console errors, focus and keyboard operation. At desktop,
tablet and narrow phone sizes, persistent controls must remain reachable without
document-wide horizontal overflow; dense tables may scroll within their region.

Keep session reports and screenshots in ignored `.internal/` storage. Public
guidance records repeatable scenarios and limitations rather than run receipts.
