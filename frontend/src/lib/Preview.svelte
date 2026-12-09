<script lang="ts">
  import { onMount, untrack, type Snippet } from 'svelte';
  import Icon from './Icon.svelte';
  import { readResponse } from './api';
  import type { Document } from './format';
  import { adjacentPage, type EvidenceDirection, type EvidencePager } from './evidence-navigation';
  let { document, showTitle = true, pager, startAtEnd = false, oncontrols }: { document: Document; showTitle?: boolean; pager?: EvidencePager; startAtEnd?: boolean; oncontrols?: (controls: Snippet | undefined) => void } = $props();
  let page = $state(0), pages = $state(1), image = $state(''), rows = $state<string[][]>([]);
  let openAtEnd = $state(untrack(() => startAtEnd));
  let loading = $state(true), error = $state(''), zoom = $state(false);
  let menu = $state(false);
  let menuElement = $state<HTMLDivElement>();
  let menuButton = $state<HTMLButtonElement>();
  function keyboard(event: KeyboardEvent) { if (event.key === 'Escape' && menu) { menu = false; menuButton?.focus(); } }
  function dismissMenu(event: MouseEvent) { if (event.target instanceof Node && !menuElement?.contains(event.target)) menu = false; }
  let raw = $state(false), metadata = $state(''), metadataError = $state('');
  async function toggleMetadata() {
    raw = !raw;
    if (!raw || metadata) return;
    metadataError = '';
    try { metadata = JSON.stringify(await readResponse(await fetch(`/api/documents/${document.id}/metadata`), 'Could not load document metadata.'), null, 2); }
    catch(e) { metadataError = e instanceof Error ? e.message : 'Metadata unavailable.'; }
  }
  let frame: HTMLDivElement;
  let fullscreen = $state(false);
  $effect(() => {
    oncontrols?.(fullscreen ? undefined : controls);
    return () => oncontrols?.(undefined);
  });
  let request = 0;
  async function load() {
    const current = ++request;
    loading = true; error = '';
    try {
      const response = await fetch(`/api/documents/${document.id}/preview?page=${page}`);
      const data = await readResponse<{pages: number; image?: string; rows?: string[][]}>(response, 'Could not load this document. Try again or refresh the dashboard.');
      if (current !== request) return;
      pages = data.pages;
      if (openAtEnd) {
        openAtEnd = false;
        if (data.pages > 1) { page = data.pages - 1; return; }
      }
      image = data.image || ''; rows = data.rows || [];
    } catch (e) { if (current === request) error = e instanceof Error ? e.message : 'Preview unavailable.'; }
    finally { if (current === request) loading = false; }
  }
  $effect(() => { document.id; page; void load(); });
  onMount(() => () => { request++; });
  function move(direction: EvidenceDirection) {
    raw = false;
    const next = adjacentPage(page, pages, direction);
    if (next !== undefined) page = next;
    else pager?.onboundary(direction);
  }
</script>
<svelte:window onkeydown={keyboard} onclick={dismissMenu}/>
<svelte:document onfullscreenchange={() => fullscreen = frame?.ownerDocument.fullscreenElement === frame}/>
{#snippet controls()}
  <div class="source-tools" class:compact={!showTitle}>
    {#if showTitle}<span class="source-label"><Icon name="file" size={21}/><span title={document.title}>{document.title}</span></span>{/if}
    <div class="actions preview-actions">
      {#if raw}<button class="icon-button preview-back" aria-label="Back to preview" title="Back to preview" onclick={toggleMetadata}><Icon name="left" size={20}/></button>{/if}
      <div class="evidence-pager" role="group" aria-label="Evidence navigation">
        <button class="icon-button" aria-label="Previous evidence" title="Previous page, document or row" disabled={loading || (page === 0 && !pager?.hasPrevious)} onclick={() => move(-1)}><Icon name="left" size={20}/></button>
        <span class="evidence-position" aria-live="polite">{#if pager}Doc {pager.documentIndex + 1} / {pager.documentCount}{' – '}{/if}Page {page + 1} / {pages}</span>
        <button class="icon-button" aria-label="Next evidence" title="Next page, document or row" disabled={loading || (page >= pages - 1 && !pager?.hasNext)} onclick={() => move(1)}><Icon name="right" size={20}/></button>
      </div>
      <div class="preview-utilities">
      {#if !raw}<button class="icon-button" class:active={zoom} aria-label="Zoom document" aria-pressed={zoom} onclick={() => zoom = !zoom}><Icon name="review"/></button>{/if}
      <div class="menu-wrap" bind:this={menuElement}><button class="icon-button" bind:this={menuButton} aria-label="Document options" aria-expanded={menu} onclick={() => menu = !menu}><Icon name="more"/></button>{#if menu}<div class="menu">
        <a href={`/api/documents/${document.id}/file`} target="_blank" rel="noreferrer" onclick={() => menu = false}>Open original</a>
        <a href={`/api/documents/${document.id}/file?download=true`} onclick={() => menu = false}>Download document</a>
        <button onclick={() => {menu = false; void toggleMetadata();}}>{raw ? 'Show preview' : 'Raw JSON'}</button>
        <button onclick={() => {menu = false; void frame.requestFullscreen();}}>Expand document</button>
      </div>{/if}</div>
      </div>
    </div>
  </div>
{/snippet}
<div class="source" bind:this={frame} class:zoom>
  {#if !oncontrols || fullscreen}{@render controls()}{/if}
  <div class="page-canvas" aria-busy={loading}>
    {#if raw}{#if metadataError}<div class="empty" role="alert">{metadataError}</div>{:else}<pre class="metadata-json">{metadata || 'Loading metadata…'}</pre>{/if}
    {:else if error}<div class="empty" role="alert"><p>{error}</p><button onclick={load}>Try again</button></div>
    {:else if loading}<div class="empty">Loading document…</div>
    {:else if image}<img class="pdf-page" src={image} alt={`${document.title}, page ${page + 1}`} onerror={() => error = 'Could not load this page. Restore the source file and try again.'} />
    {:else}<div class="sheet-scroll"><table class="sheet"><tbody>{#each rows as row}<tr>{#each row as cell}<td>{cell}</td>{/each}</tr>{/each}</tbody></table></div>{/if}
  </div>
</div>
