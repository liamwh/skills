<script lang="ts" module>
  export interface Column<T> {
    id: string;
    label: string;
    /** Sort, search and filter value. */
    value: (row: T) => string | number;
    size: number;
    /** Offer the distinct values as a filter. */
    facet?: boolean;
    hidden?: boolean;
    align?: 'right';
    fixed?: boolean;
  }
</script>

<script lang="ts" generics="T">
  import type { Snippet } from 'svelte';
  import {
    createTable, functionalUpdate, getCoreRowModel, getExpandedRowModel, getFilteredRowModel,
    getPaginationRowModel, getSortedRowModel, type ColumnDef, type SortingState, type TableState, type Updater,
  } from '@tanstack/table-core';
  import Columns from '@lucide/svelte/icons/columns-3';
  import Funnel from '@lucide/svelte/icons/funnel';
  import Down from '@lucide/svelte/icons/chevron-down';
  import Right from '@lucide/svelte/icons/chevron-right';
  import ArrowUp from '@lucide/svelte/icons/arrow-up';
  import ArrowDown from '@lucide/svelte/icons/arrow-down';
  import { untrack } from 'svelte';
  import type { Meaning } from '../lib/semantics';
  import { plural } from '../lib/text';
  import Status from './Status.svelte';

  let { label, noun, rows, columns, rowKey, rowName, lamp, cell, detail, sort = [], extra }: {
    label: string;
    noun: string;
    rows: T[];
    columns: Column<T>[];
    rowKey: (row: T) => string;
    rowName: (row: T) => string;
    lamp: (row: T) => Meaning;
    cell: Snippet<[string, T]>;
    detail: Snippet<[T]>;
    sort?: SortingState;
    extra?: Snippet;
  } = $props();

  const uid = $props.id();
  const defs = $derived<ColumnDef<T>[]>(
    columns.map((c) => ({
      id: c.id,
      header: c.label,
      accessorFn: c.value,
      size: c.size,
      minSize: 64,
      enableHiding: !c.fixed,
      sortDescFirst: false,
      sortingFn: (a, b, id) => {
        const x = a.getValue<string | number>(id);
        const y = b.getValue<string | number>(id);
        return typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y), undefined, { numeric: true });
      },
      filterFn: (row, id, selected: string[]) => selected.includes(String(row.getValue(id))),
    })),
  );

  const table = createTable<T>({
    data: [], columns: [], state: {}, onStateChange: () => {}, renderFallbackValue: null,
    getCoreRowModel: getCoreRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    getExpandedRowModel: getExpandedRowModel(),
  });

  // table-core is framework free: it holds no state of its own, so every change replaces this object.
  let tableState = $state.raw<TableState>(
    untrack(() => ({
      ...table.initialState,
      sorting: sort,
      pagination: { pageIndex: 0, pageSize: 25 },
      columnVisibility: Object.fromEntries(columns.filter((c) => c.hidden).map((c) => [c.id, false])),
    })),
  );

  // A smaller data set must not leave the reader on a page that no longer exists.
  const page = $derived(Math.min(tableState.pagination.pageIndex, Math.max(0, Math.ceil(rows.length / tableState.pagination.pageSize) - 1)));

  const view = $derived.by(() => {
    table.setOptions((old) => ({
      ...old,
      data: rows,
      columns: defs,
      state: { ...tableState, pagination: { ...tableState.pagination, pageIndex: page } },
      getRowId: rowKey,
      getRowCanExpand: () => true,
      paginateExpandedRows: false,
      autoResetPageIndex: false,
      autoResetExpanded: false,
      columnResizeMode: 'onChange',
      enableMultiSort: true,
      isMultiSortEvent: (event) => (event as MouseEvent).shiftKey,
      globalFilterFn: (row, id, needle: string) => String(row.getValue(id)).toLowerCase().includes(needle.toLowerCase()),
      getColumnCanGlobalFilter: () => true,
      onStateChange: (update: Updater<TableState>) => {
        tableState = functionalUpdate(update, tableState);
      },
    }));
    return {
      // table-core memoises header objects, so their state is copied out for Svelte to see it change.
      headers: (table.getHeaderGroups()[0]?.headers ?? []).map((header) => ({
        id: header.id,
        size: header.getSize(),
        sorted: header.column.getIsSorted(),
        sortIndex: header.column.getSortIndex(),
        sort: header.column.getToggleSortingHandler(),
        resize: header.getResizeHandler(),
      })),
      rows: table.getRowModel().rows.map((row) => ({ id: row.id, original: row.original, open: row.getIsExpanded(), toggle: () => row.toggleExpanded() })),
      shown: table.getFilteredRowModel().rows.length,
      pages: table.getPageCount(),
      leaf: table.getAllLeafColumns().map((c) => ({ id: c.id, visible: c.getIsVisible(), canHide: c.getCanHide(), toggle: c.toggleVisibility })),
      width: table.getTotalSize() + 40,
    };
  });

  const byId = $derived(new Map(columns.map((c) => [c.id, c])));
  const facets = $derived(
    columns.filter((c) => c.facet).map((c) => ({
      column: c,
      options: [...new Set(rows.map((r) => String(c.value(r))))].sort(),
      selected: (tableState.columnFilters.find((f) => f.id === c.id)?.value as string[] | undefined) ?? [],
    })),
  );
  const filtered = $derived(tableState.columnFilters.length > 0 || Boolean(tableState.globalFilter));

  function setFacet(id: string, option: string, on: boolean, selected: string[]) {
    const next = on ? [...selected, option] : selected.filter((o) => o !== option);
    table.getColumn(id)?.setFilterValue(next.length ? next : undefined);
    table.setPageIndex(0);
  }

  function nudge(id: string, size: number, delta: number) {
    table.setColumnSizing((old) => ({ ...old, [id]: Math.max(64, size + delta) }));
  }

  /** Closes a filter or column menu when focus leaves it or Escape is pressed. */
  function menu(node: HTMLDetailsElement) {
    const away = (event: Event) => {
      if (!node.contains(event.target as Node)) node.open = false;
    };
    const escape = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && node.open) {
        node.open = false;
        node.querySelector('summary')?.focus();
      }
    };
    document.addEventListener('click', away);
    node.addEventListener('keydown', escape);
    return () => document.removeEventListener('click', away);
  }
</script>

<div data-testid={`table-${label.toLowerCase().replaceAll(' ', '-')}`}>
  <div class="mb-2 flex flex-wrap items-center gap-2 no-print">
    <input
      type="search" class="field w-52" placeholder={`Search ${noun}s`} aria-label={`Search ${label}`}
      value={tableState.globalFilter ?? ''}
      oninput={(e) => { table.setGlobalFilter(e.currentTarget.value); table.setPageIndex(0); }}
    />
    {#each facets as facet (facet.column.id)}
      <details class="relative" {@attach menu}>
        <summary class={['btn', facet.selected.length && 'border-fg!']}>
          <Funnel size={13} aria-hidden="true" />{facet.column.label}{#if facet.selected.length}<span class="display">{facet.selected.length}</span>{/if}
        </summary>
        <fieldset class="absolute z-20 mt-1 max-h-72 min-w-52 max-md:fixed max-md:inset-x-3 overflow-auto rounded-md border border-rule bg-surface p-2 shadow-lg">
          <legend class="sr-only">{facet.column.label}</legend>
          {#each facet.options as option (option)}
            <label class="flex items-center gap-2 rounded px-1 py-1 whitespace-nowrap hover:bg-rail">
              <input type="checkbox" checked={facet.selected.includes(option)} onchange={(e) => setFacet(facet.column.id, option, e.currentTarget.checked, facet.selected)} />
              {option}
            </label>
          {/each}
        </fieldset>
      </details>
    {/each}
    {@render extra?.()}
    {#if filtered}
      <button type="button" class="link rounded" onclick={() => { table.resetColumnFilters(true); table.resetGlobalFilter(true); table.setPageIndex(0); }}>Clear filters</button>
    {/if}
    <span class="ml-auto text-muted" aria-live="polite">{view.shown} of {plural(rows.length, noun)}</span>
    <select class="field md:hidden" aria-label={`Sort ${label}`} onchange={(e) => table.setSorting(e.currentTarget.value ? [{ id: e.currentTarget.value, desc: false }] : sort)}>
      <option value="">Default order</option>
      {#each columns as column (column.id)}<option value={column.id}>Sort by {column.label.toLowerCase()}</option>{/each}
    </select>
    <details class="relative" {@attach menu}>
      <summary class="btn"><Columns size={13} aria-hidden="true" />Columns</summary>
      <fieldset class="absolute right-0 z-20 mt-1 max-h-72 min-w-48 overflow-auto max-md:fixed max-md:inset-x-3 rounded-md border border-rule bg-surface p-2 shadow-lg">
        <legend class="sr-only">Visible columns</legend>
        {#each view.leaf as column (column.id)}
          <label class="flex items-center gap-2 rounded px-1 py-1 whitespace-nowrap hover:bg-rail">
            <input type="checkbox" checked={column.visible} disabled={!column.canHide} onchange={(e) => column.toggle(e.currentTarget.checked)} />
            {byId.get(column.id)?.label}
          </label>
        {/each}
      </fieldset>
    </details>
  </div>

  <div class="rounded-md border border-line bg-surface md:overflow-x-auto">
    <table class="w-full table-fixed border-collapse text-left text-[13px] max-md:block md:w-[max(100%,var(--table-width))]" style:--table-width={`${view.width}px`} aria-label={label}>
      <colgroup class="max-md:hidden">
        <col style:width="40px" />
        {#each view.headers as header (header.id)}<col style:width={`${header.size}px`} />{/each}
      </colgroup>
      <thead class="border-b border-rule text-[12px] text-muted max-md:hidden">
        <tr>
          <th class="p-0"><span class="sr-only">Details</span></th>
          {#each view.headers as header (header.id)}
            {const column = $derived(byId.get(header.id)!)}
            {const sorted = $derived(header.sorted)}
            <th scope="col" class={['relative px-2 py-1.5 align-bottom font-semibold', column.align === 'right' && 'text-right']} aria-sort={sorted === 'asc' ? 'ascending' : sorted === 'desc' ? 'descending' : 'none'}>
              <button type="button" class="inline-flex items-center gap-1 rounded text-left font-semibold hover:text-fg" onclick={(e) => header.sort?.(e)} title="Sort. Hold Shift to sort by several columns.">
                {column.label}
                {#if sorted === 'asc'}<ArrowUp size={12} aria-hidden="true" />{:else if sorted === 'desc'}<ArrowDown size={12} aria-hidden="true" />{/if}
                {#if sorted && tableState.sorting.length > 1}<span class="display">{header.sortIndex + 1}</span>{/if}
              </button>
              <button
                type="button" aria-label={`Resize ${column.label}. Use left and right arrow keys.`}
                class="absolute top-0 right-0 h-full w-1.5 cursor-col-resize touch-none hover:bg-rule focus-visible:bg-run"
                onmousedown={header.resize} ontouchstart={header.resize}
                onkeydown={(e) => {
                  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
                    e.preventDefault();
                    nudge(header.id, header.size, e.key === 'ArrowLeft' ? -16 : 16);
                  }
                }}
              ></button>
            </th>
          {/each}
        </tr>
      </thead>
      <tbody class="max-md:block">
        {#each view.rows as row (row.id)}
          <tr class={['border-b border-line align-top max-md:grid max-md:grid-cols-[2.5rem_1fr_1fr] max-md:py-1', row.open ? 'bg-rail/60' : 'hover:bg-rail/40']} data-row={row.id}>
            <td class="py-1.5 pl-2 max-md:row-span-12">
              <button type="button" class="flex items-center gap-0.5 rounded" aria-expanded={row.open} aria-controls={`${uid}-${row.id}`} aria-label={`Details for ${rowName(row.original)}: ${lamp(row.original).label}`} onclick={row.toggle}>
                {#if row.open}<Down size={14} aria-hidden="true" class="text-muted" />{:else}<Right size={14} aria-hidden="true" class="text-muted" />{/if}
                <Status meaning={lamp(row.original)} label="" />
              </button>
            </td>
            {#each view.headers as header, index (header.id)}
              {const column = $derived(byId.get(header.id)!)}
              <td
                class={['px-2 py-1.5 wrap-break-word max-md:block max-md:min-w-0 max-md:py-0.5', index === 0 && 'max-md:col-span-2', column.align === 'right' && 'md:text-right']}
                data-column={header.id}
              >
                {#if index > 0}<span class="block text-[11px] text-muted md:hidden">{column.label}</span>{/if}
                {@render cell(header.id, row.original)}
              </td>
            {/each}
          </tr>
          {#if row.open}
            <tr id={`${uid}-${row.id}`} class="border-b border-rule bg-rail/30 max-md:block">
              <td colspan={view.headers.length + 1} class="px-3 py-3 md:pl-12 max-md:block">{@render detail(row.original)}</td>
            </tr>
          {/if}
        {:else}
          <tr class="max-md:block"><td colspan={view.headers.length + 1} class="p-4 text-muted max-md:block">{rows.length ? `No ${noun}s match these filters.` : `No ${noun}s to show.`}</td></tr>
        {/each}
      </tbody>
    </table>
  </div>

  {#if view.shown > 25}
    <div class="mt-2 flex flex-wrap items-center gap-2 no-print">
      <button type="button" class="btn" disabled={page === 0} onclick={() => table.previousPage()}>Previous</button>
      <span>Page {page + 1} of {view.pages}</span>
      <button type="button" class="btn" disabled={page + 1 >= view.pages} onclick={() => table.nextPage()}>Next</button>
      <label class="ml-2 text-muted">Rows per page
        <select class="field" value={tableState.pagination.pageSize} onchange={(e) => { table.setPageSize(Number(e.currentTarget.value)); table.setPageIndex(0); }}>
          {#each [25, 50, 100] as size (size)}<option value={size}>{size}</option>{/each}
        </select>
      </label>
    </div>
  {/if}
</div>
