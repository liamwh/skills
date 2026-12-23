<script lang="ts">
  import Archive from '@lucide/svelte/icons/archive';
  import Bot from '@lucide/svelte/icons/bot';
  import BotOff from '@lucide/svelte/icons/bot-message-square';
  import Check from '@lucide/svelte/icons/circle-check';
  import Clock from '@lucide/svelte/icons/clock';
  import Eye from '@lucide/svelte/icons/eye';
  import Help from '@lucide/svelte/icons/circle-question-mark';
  import Infer from '@lucide/svelte/icons/lightbulb';
  import Link from '@lucide/svelte/icons/link';
  import Loader from '@lucide/svelte/icons/circle-play';
  import Minus from '@lucide/svelte/icons/circle-minus';
  import Pause from '@lucide/svelte/icons/circle-pause';
  import Draft from '@lucide/svelte/icons/pencil-line';
  import Report from '@lucide/svelte/icons/message-square';
  import Review from '@lucide/svelte/icons/glasses';
  import Shield from '@lucide/svelte/icons/shield-check';
  import Trash from '@lucide/svelte/icons/trash-2';
  import Alert from '@lucide/svelte/icons/octagon-alert';
  import User from '@lucide/svelte/icons/user-round';
  import X from '@lucide/svelte/icons/circle-x';
  import type { Glyph } from '../lib/semantics';

  let { glyph, size = 15 }: { glyph: Glyph; size?: number } = $props();

  const icons = {
    archive: Archive, agent: Bot, new: BotOff, check: Check, clock: Clock, eye: Eye, help: Help, infer: Infer,
    link: Link, run: Loader, minus: Minus, pause: Pause, draft: Draft, report: Report, review: Review,
    shield: Shield, trash: Trash, alert: Alert, you: User, x: X,
  } satisfies Record<Glyph, typeof Check>;

  const Component = $derived(icons[glyph]);
</script>

<Component {size} aria-hidden="true" class="shrink-0" />
