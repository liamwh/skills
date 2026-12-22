<script>
 import { createTable, getCoreRowModel, getFilteredRowModel, getSortedRowModel, getPaginationRowModel, functionalUpdate } from '@tanstack/table-core';
 let { title, rows, columns } = $props();
 const display = v => v == null ? 'Unknown' : typeof v === 'object' ? JSON.stringify(v) : String(v);
 let state = $state({sorting:[],globalFilter:'',columnFilters:[],columnVisibility:{},pagination:{pageIndex:0,pageSize:25}});
 const table = createTable({data:[],columns:[],state:{},onStateChange:()=>{},renderFallbackValue:null,getCoreRowModel:getCoreRowModel(),getFilteredRowModel:getFilteredRowModel(),getSortedRowModel:getSortedRowModel(),getPaginationRowModel:getPaginationRowModel(),autoResetPageIndex:false});
 let model = $derived.by(()=>{
   table.setOptions(old=>({...old,data:rows??[],columns:columns.map(id=>({id,accessorFn:r=>r[id],header:id,enableGlobalFilter:true,filterFn:(row,key,value)=>display(row.getValue(key)).toLowerCase().includes(String(value).toLowerCase()),sortingFn:(a,b,key)=>{const x=a.getValue(key),y=b.getValue(key);return typeof x==='number'&&typeof y==='number'?x-y:display(x).localeCompare(display(y),undefined,{numeric:true});}})),state:{...table.initialState,...state},onStateChange:u=>{state=functionalUpdate(u,{...table.initialState,...state});},globalFilterFn:(row,key,value)=>display(row.getValue(key)).toLowerCase().includes(String(value).toLowerCase()),getColumnCanGlobalFilter:()=>true}));
   return {headers:table.getHeaderGroups(),rows:table.getRowModel().rows,count:table.getFilteredRowModel().rows.length,pages:table.getPageCount(),visible:table.getAllLeafColumns()};
 });
 function search(v){state={...state,globalFilter:v,pagination:{...state.pagination,pageIndex:0}};}
 function filter(c,v){c.setFilterValue(v);table.setPageIndex(0);}
 function safeLink(v){try{return typeof v==='string'&&new URL(v).protocol==='https:'}catch{return false}}
</script>
<section class="my-6 rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-900 print:break-inside-avoid">
 <h2 class="text-lg font-semibold">{title}</h2>
 {#if rows == null}<p class="mt-2 text-amber-700 dark:text-amber-300">Unknown — collection unavailable.</p>
 {:else}
 <div class="my-3 flex flex-wrap items-center gap-3 print:hidden">
 <input aria-label={'Search '+title} placeholder="Search table…" class="rounded border border-slate-400 px-3 py-2" value={state.globalFilter} oninput={e=>search(e.currentTarget.value)}/>
 <details><summary class="cursor-pointer">Columns</summary>{#each model.visible as c}<label class="block"><input type="checkbox" checked={c.getIsVisible()} onchange={e=>c.toggleVisibility(e.currentTarget.checked)}/> {c.id}</label>{/each}</details>
 <span class="text-sm">{model.count} of {rows.length} rows</span></div>
 <div class="overflow-x-auto"><table class="w-full border-collapse text-left text-sm"><thead>{#each model.headers as group}<tr>{#each group.headers as h}<th class="border-b border-slate-300 p-2 align-top dark:border-slate-700" aria-sort={h.column.getIsSorted()==='asc'?'ascending':h.column.getIsSorted()==='desc'?'descending':'none'}><button class="font-semibold" onclick={e=>h.column.toggleSorting(undefined,e.shiftKey)}>{h.column.id} {h.column.getIsSorted()==='asc'?'↑':h.column.getIsSorted()==='desc'?'↓':'↕'}</button><input class="mt-1 block w-full min-w-20 rounded border border-slate-300 p-1 font-normal print:hidden" aria-label={'Filter '+h.column.id} placeholder="Filter" value={h.column.getFilterValue()??''} oninput={e=>filter(h.column,e.currentTarget.value)}/></th>{/each}</tr>{/each}</thead><tbody>{#each model.rows as row}<tr class="border-b border-slate-200 dark:border-slate-800">{#each row.getVisibleCells() as cell}<td class="max-w-md break-words p-2 align-top">{#if ['url','html_url'].includes(cell.column.id)&&safeLink(cell.getValue())}<a class="underline" href={cell.getValue()} rel="noreferrer">Open ↗</a>{:else}{display(cell.getValue())}{/if}</td>{/each}</tr>{/each}</tbody></table></div>
 <div class="mt-3 flex flex-wrap items-center gap-3 text-sm print:hidden"><button disabled={state.pagination.pageIndex===0} onclick={()=>table.previousPage()} class="rounded border px-3 py-1 disabled:opacity-40">Previous</button><span>Page {model.pages?state.pagination.pageIndex+1:0} of {model.pages}</span><button disabled={state.pagination.pageIndex+1>=model.pages} onclick={()=>table.nextPage()} class="rounded border px-3 py-1 disabled:opacity-40">Next</button><label>Rows <select value={state.pagination.pageSize} onchange={e=>{table.setPageSize(Number(e.currentTarget.value));table.setPageIndex(0);}}>{#each [25,50,100,Math.max(100,rows.length)] as n}<option value={n}>{n}</option>{/each}</select></label></div>
 {/if}
</section>
