// Checks that every skill under skills/ is well formed and wired into the
// plugin manifest and the README, so a new skill cannot half-ship.
// Run with `bun run check`.
//
// Frontmatter is parsed with `yaml`, the parser the `skills` CLI uses, so a
// skill that installer would skip fails here first.
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

import { parseDocument } from "yaml";

const root = fileURLToPath(new URL("..", import.meta.url));
const read = (path) => readFileSync(join(root, path), "utf8");

const failures = [];
const fail = (where, message) => failures.push(`${where}: ${message}`);

// Parses YAML and returns the mapping, or undefined after recording the first error.
function yaml(file, text) {
  const doc = parseDocument(text, { strict: true, uniqueKeys: true });
  if (doc.errors.length > 0) {
    fail(file, doc.errors[0].message.split("\n")[0]);
    return undefined;
  }
  const data = doc.toJS();
  if (data === null || typeof data !== "object") {
    fail(file, "not a YAML mapping");
    return undefined;
  }
  return data;
}

// Lists the Markdown files in a directory, at any depth, skipping installed dependencies.
function markdownFiles(dir) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) return entry.name === "node_modules" ? [] : markdownFiles(path);
    return entry.name.endsWith(".md") ? [path] : [];
  });
}

const MANIFEST = ".claude-plugin/plugin.json";
const MARKETPLACE = ".claude-plugin/marketplace.json";

// 1. Every skill on disk parses and follows the naming and invocation rules.
const skillNames = readdirSync(join(root, "skills"), { withFileTypes: true })
  .filter((entry) => entry.isDirectory())
  .map((entry) => entry.name);

const skills = [];
for (const name of skillNames) {
  const dir = `skills/${name}`;
  const file = `${dir}/SKILL.md`;
  if (!existsSync(join(root, file))) {
    fail(dir, "no SKILL.md");
    continue;
  }
  const block = read(file).match(/^---\r?\n([\s\S]*?)\r?\n---/);
  if (!block) {
    fail(file, "no frontmatter block");
    continue;
  }
  const meta = yaml(file, block[1]);
  if (meta === undefined) continue;

  for (const key of ["name", "description"]) {
    if (typeof meta[key] !== "string" || meta[key].trim() === "") {
      fail(file, `missing \`${key}\``);
    }
  }
  if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(name)) {
    fail(dir, "directory name must be lowercase words joined by hyphens");
  }
  if (meta.name !== name) {
    fail(file, `\`name\` is ${JSON.stringify(meta.name)}, expected "${name}"`);
  }
  if (typeof meta.description === "string" && meta.description.length > 1024) {
    fail(file, "`description` is longer than 1024 characters");
  }

  // A skill is user-invoked in both harnesses or in neither.
  const userInvoked = meta["disable-model-invocation"] === true;
  const codexFile = `${dir}/agents/openai.yaml`;
  if (!existsSync(join(root, codexFile))) {
    fail(dir, "no agents/openai.yaml");
  } else {
    const codex = yaml(codexFile, read(codexFile));
    if (codex !== undefined) {
      for (const key of ["display_name", "short_description"]) {
        if (typeof codex.interface?.[key] !== "string" || codex.interface[key].trim() === "") {
          fail(codexFile, `missing \`interface.${key}\``);
        }
      }
      const implicit = codex.policy?.allow_implicit_invocation;
      if (userInvoked ? implicit !== false : implicit === false) {
        fail(
          codexFile,
          userInvoked
            ? "`policy.allow_implicit_invocation` must be false, to match `disable-model-invocation: true`"
            : "`policy.allow_implicit_invocation: false` needs `disable-model-invocation: true` in the frontmatter, or remove it",
        );
      }
    }
  }

  // Relative links inside the skill resolve, so a disclosed reference is never missing.
  for (const md of markdownFiles(join(root, dir))) {
    for (const [, target] of readFileSync(md, "utf8").matchAll(/\]\(([^)\s]+)/g)) {
      if (/^(?:[a-z][a-z0-9+.-]*:|#|\/)/i.test(target)) continue;
      const path = decodeURIComponent(target.split("#")[0]);
      if (!existsSync(join(dirname(md), path))) {
        fail(relative(root, md), `broken link to ${path}`);
      }
    }
  }
  skills.push({ name, file });
}

// 2. The plugin manifest ships every skill on disk and nothing else.
const manifest = JSON.parse(read(MANIFEST));
if (!/^\d+\.\d+\.\d+$/.test(manifest.version ?? "")) {
  fail(MANIFEST, "`version` must be major.minor.patch");
}
const shipped = new Set(
  (manifest.skills ?? []).map((path) => path.replace(/^\.\/skills\//, "").replace(/\/$/, "")),
);
for (const { name, file } of skills) {
  if (!shipped.has(name)) fail(file, `not listed under \`skills\` in ${MANIFEST}`);
}
for (const name of shipped) {
  if (!skillNames.includes(name)) fail(MANIFEST, `"./skills/${name}" does not exist`);
}

// 3. The README links every shipped skill, and nothing that is missing.
const readme = read("README.md");
for (const { name, file } of skills) {
  if (!readme.includes(`skills/${name}/SKILL.md`)) fail(file, "not linked from README.md");
}
for (const match of readme.matchAll(/\]\([^)]*?skills\/([a-z0-9-]+)\//g)) {
  if (!skillNames.includes(match[1])) {
    fail("README.md", `links to skills/${match[1]}, which does not exist`);
  }
}

// 4. The marketplace's root plugin is the one the manifest describes, and the
//    README installs it by both names.
const marketplace = JSON.parse(read(MARKETPLACE));
const entry = marketplace.plugins?.find((plugin) => plugin.source === "./");
if (entry === undefined) {
  fail(MARKETPLACE, 'no plugin with "source": "./"');
} else if (entry.name !== manifest.name) {
  fail(MARKETPLACE, `plugin "${entry.name}" is not "${manifest.name}" from ${MANIFEST}`);
}
if (!readme.includes(`${manifest.name}@${marketplace.name}`)) {
  fail("README.md", `does not install ${manifest.name}@${marketplace.name}`);
}

if (failures.length > 0) {
  console.error(failures.join("\n"));
  console.error(`\n${failures.length} problem(s). AGENTS.md lists what a skill must satisfy.`);
  process.exit(1);
}
console.log(`${skills.length} skill(s) parse and ship.`);
