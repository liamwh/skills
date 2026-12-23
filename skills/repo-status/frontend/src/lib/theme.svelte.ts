// System preference by default, with a manual override that survives reloads when storage is allowed.
export type ThemeMode = 'system' | 'light' | 'dark';
const KEY = 'repo-status-theme';

function stored(): ThemeMode {
  try {
    const value = localStorage.getItem(KEY);
    return value === 'light' || value === 'dark' ? value : 'system';
  } catch {
    return 'system';
  }
}

class Theme {
  mode = $state<ThemeMode>(stored());
  #media = matchMedia('(prefers-color-scheme: dark)');

  constructor() {
    this.#media.addEventListener('change', () => this.apply());
    this.apply();
  }

  set(mode: ThemeMode) {
    this.mode = mode;
    try {
      localStorage.setItem(KEY, mode);
    } catch {
      // Private browsing and some file:// contexts refuse storage; the choice then lasts for this view.
    }
    this.apply();
  }

  apply() {
    const dark = this.mode === 'dark' || (this.mode === 'system' && this.#media.matches);
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  }
}

export const theme = new Theme();
