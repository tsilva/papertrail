<script lang="ts">
  import { onMount } from 'svelte';
  import Transactions from './Transactions.svelte';
  import Documents from './Documents.svelte';
  import Icon from './lib/Icon.svelte';
  import { monthName, type State, type Transaction, type UnmatchedDocument } from './lib/format';
  import { decisionQueue, editing, selectionAfterDecision, transactionQueue } from './lib/review-state';
  import { readResponse } from './lib/api';
  import brand from '../papertrail-icon.png';
  let dataset = $state<State>({ documents: [], transactions: [], months: [], errors: [], export_months: [], statements: [], unmatched_documents: [], token: '' });
  let tab = $state(location.hash === '#documents' ? 'documents' : 'transactions');
  let month = $state(''), selected = $state(''), loading = $state(true), error = $state('');
  let pending = $state<string[]>([]);
  let busy = $derived(pending.length > 0);
  const enqueueDecision = decisionQueue(ids => pending = ids);
  let documentQuery = $state(''), documentType = $state(''), documentSelected = $state('');
  let transactionQuery = $state(''), transactionBank = $state(''), transactionFilter = $state('all'), transactionFile = $state('');
  let undo = $state<{ id: string; action: 'approve' | 'reject' | 'clear'; revision: string } | null>(null);
  async function read(response: Response): Promise<State> { return readResponse<State>(response, 'Unable to load dashboard data. Try refreshing.'); }
  async function refresh() {
    loading = true; error = '';
    try { const firstLoad = !dataset.token; dataset = await read(await fetch('/api/state')); if (firstLoad) month = dataset.export_months[0] || dataset.months[0] || ''; }
    catch (e) { error = e instanceof Error ? e.message : 'Unable to load documents.'; }
    finally { loading = false; }
  }
  async function decide(row: Transaction, action: 'approve' | 'reject' | 'clear', restoring = false) {
    if (!busy) error = '';
    return enqueueDecision(row.id, async () => {
      try {
        const next = await read(await fetch(`/api/transactions/${row.id}/decision`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'x-papertrail-token': dataset.token }, body: JSON.stringify({ action, revision: row.revision }) }));
        undo = restoring ? null : { id: row.id, revision: next.transactions.find(t => t.id === row.id)!.revision, action: row.status === 'approved' ? 'approve' : row.status === 'rejected' ? 'reject' : 'clear' };
        if (restoring && month && month !== row.month) month = row.month;
        const visible = (rows: Transaction[]) => transactionQueue(rows, month, transactionBank, transactionFilter, transactionQuery);
        selected = restoring ? row.id : selectionAfterDecision(visible(dataset.transactions), visible(next.transactions), row.id);
        if (restoring && !transactionQueue(next.transactions, month, transactionBank, transactionFilter, transactionQuery).some(t => t.id === row.id)) { transactionBank = ''; transactionFilter = 'all'; transactionQuery = ''; }
        transactionFile = '';
        dataset = next;
      } catch (e) { error = e instanceof Error ? e.message : 'Unable to save decision.'; }
    });
  }
  async function expectDocument(item: UnmatchedDocument) {
    if (!busy) error = '';
    return enqueueDecision(item.id, async () => {
      try {
        dataset = await read(await fetch(`/api/unmatched/${item.id}/decision`, {method: 'POST', headers: {'Content-Type':'application/json','x-papertrail-token':dataset.token}, body: JSON.stringify({expected: !item.expected, revision:item.revision})}));
        undo = null;
      } catch(e) { error = e instanceof Error ? e.message : 'Unable to save decision.'; }
    });
  }
  async function restore() { if (busy) return; const row = dataset.transactions.find(t => t.id === undo?.id); if (row && undo) await decide({ ...row, revision: undo.revision }, undo.action, true); }
  function openTransaction(id: string) {
    const row = dataset.transactions.find(t => t.id === id);
    if (!row) return;
    selected = id; month = row.month; transactionBank = ''; transactionFilter = 'all'; transactionQuery = ''; transactionFile = '';
    location.hash = 'transactions'; tab = 'transactions';
  }
  function keyboard(event: KeyboardEvent) {
    if (editing(event) || event.metaKey || event.ctrlKey || event.altKey || event.repeat) return;
    if (event.key.toLowerCase() === 'u' && undo) { event.preventDefault(); void restore(); }
  }
  onMount(() => { void refresh(); });
</script>
<svelte:window onhashchange={() => tab = location.hash === '#documents' ? 'documents' : 'transactions'} onkeydown={keyboard}/>
<header class="app-header"><a class="brand" href="#transactions"><img src={brand} alt=""/><span>paper<span class="teal">trail</span></span></a><nav aria-label="Main navigation"><a href="#transactions" class:active={tab !== 'documents'} aria-current={tab !== 'documents' ? 'page' : undefined}><Icon name="review"/>Transactions</a><a href="#documents" class:active={tab === 'documents'} aria-current={tab === 'documents' ? 'page' : undefined}><Icon name="file"/>Documents</a></nav><div class="header-actions"><select aria-label="Month" bind:value={month} onchange={() => { selected = ''; transactionFile = ''; transactionBank = ''; }}><option value="">All months</option>{#each dataset.months as value}<option value={value}>{monthName(value)}</option>{/each}</select>{#if undo}<button class="text-button" title="Undo last decision (U)" disabled={busy} onclick={restore}>Undo</button>{/if}<button class="icon-button bare" aria-label="Refresh data" disabled={loading || busy} onclick={refresh}><Icon name="refresh"/></button></div></header>
{#if error}<div class="message error" role="alert"><span>{error}</span><button disabled={busy} onclick={refresh}>Refresh</button><button aria-label="Dismiss error" onclick={() => error = ''}><Icon name="close" size={16}/></button></div>{/if}
{#each dataset.errors as warning}<div class="message error" role="alert">{warning}</div>{/each}
<main>{#if loading}<div class="empty"><h1>Loading Papertrail…</h1></div>{:else if tab === 'documents'}<Documents documents={dataset.documents} transactions={dataset.transactions} {month} bind:query={documentQuery} bind:type={documentType} bind:selected={documentSelected} ontransaction={openTransaction}/>{:else}<Transactions documents={dataset.documents} transactions={dataset.transactions} statements={dataset.statements} unmatched={dataset.unmatched_documents} {month} exportable={dataset.export_months.includes(month)} {selected} {pending} onselect={id => selected = id} ondecision={decide} onexpected={expectDocument} bind:query={transactionQuery} bind:bank={transactionBank} bind:filter={transactionFilter} bind:file={transactionFile}/>{/if}</main>
