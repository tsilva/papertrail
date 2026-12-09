<script lang="ts">
  import { onMount, tick, type Snippet } from 'svelte';
  import Icon from './lib/Icon.svelte';
  import Preview from './lib/Preview.svelte';
  import { money, date, matchLabel, type Document, type Transaction, type Statement, type UnmatchedDocument } from './lib/format';
  import { transactionQueue } from './lib/review-state';
  import { adjacentEvidence, type EvidenceDirection } from './lib/evidence-navigation';
  let {documents, transactions, statements, unmatched, month, exportable, selected, pending, onselect, ondecision, onexpected, query = $bindable(''), bank = $bindable(''), filter = $bindable('all'), file = $bindable('')}: {
    documents: Document[]; transactions: Transaction[]; statements: Statement[]; unmatched: UnmatchedDocument[]; month: string; exportable: boolean; selected: string; pending: string[];
    onselect: (id: string) => void; ondecision: (row: Transaction, action: 'approve' | 'reject' | 'clear') => void; onexpected: (item: UnmatchedDocument) => void;
    query: string; bank: string; filter: string; file: string;
  } = $props();
  let monthStatements = $derived(statements.filter(s => !month || s.month === month));
  let visibleStatements = $derived(monthStatements.filter(s => !bank || s.id === bank));
  let monthRows = $derived(transactions.filter(t => (!month || t.month === month) && (!bank || t.statement_id === bank)));
  let rows = $derived(transactionQueue(monthRows, '', '', filter, query));
  const quickFilters = [{key: 'all', label: 'All transactions'}, {key: 'pending', label: 'Needs review'}, {key: 'approved', label: 'Approved'}, {key: 'rejected', label: 'Rejected'}];
  let orderedRows = $derived(visibleStatements.flatMap(statement => rows.filter(t => t.statement_id === statement.id)));
  let orphanRows = $derived(unmatched.filter(d => !month || d.month === month));
  let lines = $derived([
    ...orderedRows.map(item => ({id: item.id, documents: item.files.filter(id => documents.some(d => d.id === id))})),
    ...orphanRows.map(item => ({id: item.id, documents: documents.some(d => d.id === item.document_id) ? [item.document_id] : []})),
  ]);
  let activeLine = $derived(lines.find(line => line.id === selected) || lines[0]);
  let statementDocument = $state('');
  let standalone = $derived(!!statementDocument && file === statementDocument);
  let sources = $derived(activeLine?.documents.flatMap(id => documents.find(d => d.id === id) || []) || []);
  let doc = $derived(standalone ? documents.find(d => d.id === file) : sources.find(d => d.id === file) || sources[0]);
  let evidenceRow = $derived(!standalone ? orderedRows.find(t => t.id === activeLine?.id) : undefined);
  let documentIndex = $derived(sources.findIndex(source => source.id === doc?.id));
  let previous = $derived(activeLine ? adjacentEvidence(lines, activeLine.id, doc?.id || '', -1) : undefined);
  let next = $derived(activeLine ? adjacentEvidence(lines, activeLine.id, doc?.id || '', 1) : undefined);
  let startAtEnd = $state(false), previewVersion = $state(0);
  let pager = $derived(!standalone && activeLine ? {documentIndex, documentCount: sources.length, hasPrevious: !!previous, hasNext: !!next, onboundary: moveEvidence} : undefined);
  let evidence: HTMLElement;
  let layout: HTMLDivElement;
  let toolbar: HTMLDivElement;
  let previewControls = $state<Snippet>();
  function receiveControls(controls: Snippet | undefined) { previewControls = controls; }
  onMount(() => {
    // Use the layout's document position: the sticky panel's viewport position
    // changes during scroll and would otherwise keep rescaling the document.
    const fitEvidence = () => {
      const top = layout.getBoundingClientRect().top + window.scrollY;
      layout.style.setProperty('--toolbar-height', `${toolbar.getBoundingClientRect().height}px`);
      const height = `${Math.max(320, window.innerHeight - Math.max(0, top))}px`;
      if (evidence.style.getPropertyValue('--evidence-height') !== height) evidence.style.setProperty('--evidence-height', height);
    };
    const observer = new ResizeObserver(fitEvidence);
    observer.observe(document.body);
    observer.observe(toolbar);
    window.addEventListener('resize', fitEvidence);
    fitEvidence();
    return () => { observer.disconnect(); window.removeEventListener('resize', fitEvidence); };
  });
  function selectLine(id: string, document = '') {
    statementDocument = ''; startAtEnd = false; previewVersion++;
    onselect(id); file = document;
  }
  function select(item: Transaction, document = '') { selectLine(item.id, document); }
  function moveEvidence(direction: EvidenceDirection) {
    const target = direction < 0 ? previous : next;
    if (!target) return;
    statementDocument = ''; startAtEnd = direction < 0; previewVersion++;
    onselect(target.lineId); file = target.documentId;
  }
  $effect(() => {
    const id = standalone ? undefined : activeLine?.id;
    if (!id) return;
    void tick().then(() => {
      const element = layout?.querySelector<HTMLElement>(`[data-evidence-row="${CSS.escape(id)}"]`);
      if (!element) return;
      const bounds = element.getBoundingClientRect();
      if (bounds.top < toolbar.getBoundingClientRect().bottom || bounds.bottom > window.innerHeight) element.scrollIntoView({block: 'nearest', inline: 'nearest'});
    });
  });
</script>
{#snippet tableHead(label: string)}
  <colgroup><col style="width:16%"/><col style="width:44%"/><col style="width:14%"/><col style="width:12%"/><col style="width:14%"/></colgroup>
  <thead><tr><th>Date</th><th>{label}</th><th class="number">Amount</th><th class="number">Documents</th><th>Status</th></tr></thead>
{/snippet}
{#snippet selectedSummary()}
  {#if evidenceRow}<div class="selected-transaction-summary" aria-label="Selected transaction">
    <strong>{evidenceRow.description}</strong>
    <span class="number">{evidenceRow.amount !== null && evidenceRow.amount > 0 ? '+' : ''}{money(evidenceRow.amount, evidenceRow.currency)}</span>
  </div>{/if}
{/snippet}
<div class="transactions-screen">
  <div class="workspace-heading"><div><h1>Transactions</h1><p>Review bank activity with its supporting documents.</p></div><span class="workspace-count">{rows.length} {rows.length === 1 ? 'transaction' : 'transactions'}</span></div>
  <div class="filter-tabs" role="group" aria-label="Quick transaction statuses">
    {#each quickFilters as option}<button class:active={filter === option.key} aria-pressed={filter === option.key} onclick={() => {filter = option.key; onselect(''); file = '';}}>{option.label} <span>{transactionQueue(monthRows, '', '', option.key, query).length}</span></button>{/each}
  </div>
  <div class="transaction-toolbar" bind:this={toolbar}>
  <div class="transaction-filters">
    <label class="search"><Icon name="review"/><input aria-label="Search transactions" placeholder="Search transactions…" bind:value={query}/></label>
    <select aria-label="Bank account" bind:value={bank} onchange={() => {onselect(''); file = '';}}><option value="">All banks</option>{#each monthStatements as statement}<option value={statement.id}>{statement.bank}{statement.account ? ` · ${statement.account}` : ''}{#if !month || monthStatements.filter(s => s.bank === statement.bank && s.account === statement.account).length > 1} · {date(statement.period_start)}{/if}</option>{/each}</select>
    <select aria-label="Transaction status" bind:value={filter} onchange={() => {onselect(''); file = '';}}><option value="all">All statuses</option><option value="pending">Needs review</option><option value="unmatched">Unmatched</option><option value="incomplete">Incomplete</option><option value="unclassified">Unclassified</option><option value="approved">Approved</option><option value="rejected">Rejected</option></select>
    {#if exportable}<a class="icon-button month-export" href={`/api/export/${month}`} aria-label="Export month ZIP" title="Export month ZIP"><Icon name="download" size={18}/></a>{/if}
  </div>
  <div class="transaction-preview-toolbar" role="group" aria-label="Document controls">
    {#if doc}{@render previewControls?.()}
    {:else}<div class="source-tools compact"><div class="actions preview-actions"><div class="evidence-pager" role="group" aria-label="Evidence navigation">
      <button class="icon-button" aria-label="Previous evidence" title="Previous row" disabled={!previous} onclick={() => moveEvidence(-1)}><Icon name="left" size={20}/></button>
      <span class="evidence-position" aria-live="polite">Doc 0 / 0 – Page 0 / 0</span>
      <button class="icon-button" aria-label="Next evidence" title="Next row" disabled={!next} onclick={() => moveEvidence(1)}><Icon name="right" size={20}/></button>
    </div></div></div>{/if}
    {#if evidenceRow}
      {@const item = evidenceRow}
      <div class="review-decisions" role="group" aria-label="Transaction decisions" aria-busy={pending.includes(item.id)}>
        {#if item.status === 'approved' || item.status === 'rejected'}
          <span class="decision-completed-icon" class:approved={item.status === 'approved'} class:rejected={item.status === 'rejected'} role="img" aria-label={item.status === 'approved' ? 'Approved' : 'Rejected'} title={item.status === 'approved' ? 'Approved' : 'Rejected'}><Icon name={item.status === 'approved' ? 'check' : 'close'} size={20}/></span>
          <button class="decision-button" aria-label={item.status === 'approved' ? 'Undo approval' : 'Undo rejection'} title={item.status === 'approved' ? 'Undo approval' : 'Undo rejection'} disabled={pending.includes(item.id)} onclick={() => ondecision(item, 'clear')}><Icon name="undo" size={18}/>Undo</button>
        {:else}
          <button class="decision-button approve-button" aria-label="Approve transaction" title="Approve transaction" disabled={pending.includes(item.id) || !item.files.length || item.missing_files.length > 0} onclick={() => ondecision(item,'approve')}><Icon name="check" size={18}/>Approve</button>
          <button class="decision-button" aria-label="Reject transaction" title="Reject transaction" disabled={pending.includes(item.id) || !item.files.length || item.missing_files.length > 0} onclick={() => ondecision(item,'reject')}><Icon name="close" size={18}/>Reject</button>
        {/if}
      </div>
    {/if}
    <div class="mobile-selected-summary">{@render selectedSummary()}</div>
  </div>
  </div>
  <div class="transaction-layout" bind:this={layout}>
    <section class="transaction-collection" aria-label="Monthly transactions">
      {#each visibleStatements as statement}
        {@const bankRows = rows.filter(t => t.statement_id === statement.id)}
        <section class="statement-section">
          <div class="statement-heading"><div><h2>{statement.bank}{#if statement.account}<span> · {statement.account}</span>{/if}</h2><p>{date(statement.period_start)} – {date(statement.period_end)} · {statement.transaction_count} {statement.transaction_count === 1 ? 'transaction' : 'transactions'}</p></div>{#if statement.document_id}<button class="text-button" onclick={() => { statementDocument = statement.document_id; file = statement.document_id; startAtEnd = false; previewVersion++; }}>View statement</button>{/if}</div>

          {#if !statement.has_reconciliation}<div class="statement-empty" role="status">Reconciliation has not run for this statement. Run reconciliation to load its transaction matches.</div>{:else if !bankRows.length}<p class="statement-empty">No transactions match these filters.</p>{:else}
          <div class="transaction-table-scroll"><table class="transaction-table">{@render tableHead('Transaction')}<tbody>
            {#each bankRows as item}<tr data-evidence-row={item.id} class:selected={item.id === evidenceRow?.id}>
              <td>{date(item.date)}</td>
              <td><button class="transaction-link" aria-pressed={item.id === evidenceRow?.id} onclick={() => select(item)}><strong>{item.description}</strong></button></td>
              <td class="number">{item.amount !== null && item.amount > 0 ? '+' : ''}{money(item.amount, item.currency)}</td>
              <td class="transaction-files number">{#if item.files.length}<button class="text-button" aria-label={`${item.files.length} matched ${item.files.length === 1 ? 'document' : 'documents'}`} title={item.files.map(id => documents.find(d => d.id === id)?.title || 'Document').join(' · ')} onclick={() => select(item, item.files[0])}>{item.files.length}</button>{:else}<span class="muted">0</span>{/if}{#each item.missing_files as name}<small class="warning">Missing: {name}</small>{/each}</td>
              <td class="transaction-actions">
                {#if item.status === 'approved' || item.status === 'rejected'}
                  <span class="transaction-status" class:approved={item.status === 'approved'} class:rejected={item.status === 'rejected'} role="img" aria-label={item.status === 'approved' ? 'Approved' : 'Rejected'} title={item.status === 'approved' ? 'Approved' : 'Rejected'}><Icon name={item.status === 'approved' ? 'check' : 'close'} size={20}/></span>
                {:else}
                  {@const reviewLabel = item.missing_files.length ? 'Missing evidence' : item.status === 'changed' ? 'Changed' : !['exact','llm_high'].includes(item.match_status) ? matchLabel(item.match_status) : 'To review'}
                  <span class="transaction-status" class:attention={reviewLabel !== 'To review'} role={reviewLabel === 'To review' ? 'img' : undefined} aria-label={reviewLabel === 'To review' ? reviewLabel : undefined} title={reviewLabel}>{#if reviewLabel === 'To review'}<Icon name="clock" size={16}/>{:else}{reviewLabel}{/if}</span>
                {/if}
                {#if item.status === 'approved' && ['incomplete','unclassified','llm_low'].includes(item.match_status)}<small class="warning">{matchLabel(item.match_status)}</small>{/if}
              </td>
            </tr>{/each}
          </tbody></table></div>{/if}
        </section>
      {/each}
      {#if !visibleStatements.length}<div class="empty"><h2>No bank statements for this month</h2><p>Download the statements and run the monthly pipeline. Documents are still available in the Documents tab.</p></div>{/if}
      {#if orphanRows.length}
        <section class="statement-section orphan-section" aria-label="Documents without a transaction">
          <div class="statement-heading"><div><h2>Documents without a transaction</h2><p>{orphanRows.filter(d => !d.expected).length} pending · {orphanRows.filter(d => d.expected).length} expected</p></div></div>
          <div class="transaction-table-scroll"><table class="transaction-table">{@render tableHead('Document')}<tbody>
            {#each orphanRows as item}
              {@const document = documents.find(d => d.id === item.document_id)}
              <tr data-evidence-row={item.id} class:selected={!standalone && item.id === activeLine?.id}>
                <td>{date(document?.date || '')}</td>
                <td><button class="transaction-link" disabled={!document} aria-pressed={!standalone && item.id === activeLine?.id} onclick={() => selectLine(item.id, item.document_id)}><strong>{document?.title || item.filename}</strong></button></td>
                <td class="number">{money(document?.amount ?? null, document?.currency)}</td>
                <td class="transaction-files number">{#if document}<button class="text-button" aria-label="1 document" onclick={() => selectLine(item.id, item.document_id)}>1</button>{:else}<span class="muted">0</span>{/if}</td>
                <td class="transaction-actions"><button disabled={pending.includes(item.id) || !item.document_id} class="text-button" onclick={() => onexpected(item)}>{item.expected ? 'Expected · undo' : 'Mark expected'}</button></td>
              </tr>
            {/each}
          </tbody></table></div>
        </section>
      {/if}
    </section>
    <aside class="transaction-evidence" aria-label="Transaction evidence" bind:this={evidence}>
      <div class="desktop-selected-summary">{@render selectedSummary()}</div>
      {#if doc}
        {#if evidenceRow}{#each evidenceRow.warnings as warning}<p class="evidence-warning">{warning}</p>{/each}{/if}
        {#key `${activeLine?.id}:${doc.id}:${previewVersion}`}<Preview document={doc} showTitle={false} {pager} {startAtEnd} oncontrols={receiveControls}/>{/key}
      {:else}<div class="source">
        <div class="empty"><h2>No linked document</h2><p>Select a transaction or a statement to inspect its evidence.</p></div>
      </div>{/if}
    </aside>
  </div>
</div>
