import { mount } from 'svelte';
import App from './App.svelte';
import './app.css';
mount(App,{target:document.getElementById('app'),props:{data:JSON.parse(document.getElementById('report-data').textContent)}});
