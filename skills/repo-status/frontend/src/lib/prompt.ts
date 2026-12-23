// Every steering prompt has the same shape, so the recipient can act without the report.
import type { Agent, Prompt } from './schema/analysis';
import type { PullRequest } from './schema/snapshot';

export function recipientName(prompt: Prompt, agents: Agent[]): string {
  const agent = agents.find((a) => a.id === prompt.recipient.agent_id);
  if (prompt.recipient.mode === 'new') return prompt.recipient.label ?? 'a new agent';
  return agent?.name ?? prompt.recipient.label ?? prompt.recipient.agent_id ?? 'the existing agent (not identified)';
}

export function composePrompt(prompt: Prompt, agents: Agent[], prs: PullRequest[] | null, snapshotAt: string): string {
  const pr = prs?.find((p) => p.number === prompt.pr);
  const agent = agents.find((a) => a.id === prompt.recipient.agent_id);
  const to =
    prompt.recipient.mode === 'new'
      ? `Start a new agent${prompt.recipient.label ? ` (${prompt.recipient.label})` : ''}`
      : `Existing agent ${recipientName(prompt, agents)}${agent ? ` (id ${agent.id})` : ''}`;
  return [
    `To: ${to}`,
    `Task: ${prompt.task}`,
    ...(prompt.pr ? [`Pull request: #${prompt.pr}${pr ? ` ${pr.title}\n${pr.url}\nHead at snapshot: ${pr.head_sha}` : ''}`] : []),
    '',
    `Observed issue: ${prompt.observed_issue}`,
    `Proposed approach: ${prompt.proposed_solution}`,
    'Required validation:',
    ...prompt.validation.map((step) => `- ${step}`),
    `Expected outcome: ${prompt.expected_outcome}`,
    '',
    `This comes from a repository snapshot taken ${snapshotAt}. Confirm it still holds before you act.`,
  ].join('\n');
}
