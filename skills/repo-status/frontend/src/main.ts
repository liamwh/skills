import { mount } from 'svelte';
import App from './App.svelte';
import Invalid from './Invalid.svelte';
import { Payload } from './lib/schema/payload';
import './app.css';

const target = document.getElementById('app')!;

function read() {
  try {
    return Payload.safeParse(JSON.parse(document.getElementById('report-data')!.textContent ?? ''));
  } catch (error) {
    return { success: false as const, error: { issues: [{ path: [], message: String(error) }] } };
  }
}

const result = read();
if (result.success) {
  document.title = `${result.data.snapshot.repository?.name_with_owner ?? 'Repository'} status`;
  mount(App, { target, props: { payload: result.data } });
} else {
  mount(Invalid, {
    target,
    props: { issues: result.error.issues.slice(0, 20).map((i) => `${i.path.join('.') || 'data'}: ${i.message}`) },
  });
}
