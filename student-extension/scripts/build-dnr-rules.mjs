import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const projectRoot = path.resolve(__dirname, "..");
const catalogPath = path.resolve(
  projectRoot,
  "..",
  "local-agent",
  "local_agent",
  "data",
  "domain_catalog.generated.json",
);
const outputDir = path.resolve(projectRoot, "public", "dnr");
const outputPath = path.resolve(outputDir, "off-task-rules.json");

const CURATED_OFF_TASK_DOMAINS = [
  "youtube.com",
  "netflix.com",
  "hulu.com",
  "disneyplus.com",
  "roblox.com",
  "steampowered.com",
  "epicgames.com",
  "coolmathgames.com",
];

function buildRule(id, domain) {
  return {
    id,
    priority: 1,
    action: { type: "block" },
    condition: {
      urlFilter: `||${domain}^`,
      resourceTypes: ["main_frame", "sub_frame"],
    },
  };
}

async function main() {
  const rawCatalog = await readFile(catalogPath, "utf8");
  const catalog = JSON.parse(rawCatalog);
  const generatedOffTask = Array.isArray(catalog.categories?.off_task)
    ? catalog.categories.off_task
    : [];
  const domains = [
    ...new Set([...CURATED_OFF_TASK_DOMAINS, ...generatedOffTask]),
  ].sort();
  const rules = domains.map((domain, index) => buildRule(index + 1, domain));

  await mkdir(outputDir, { recursive: true });
  await writeFile(outputPath, `${JSON.stringify(rules, null, 2)}\n`, "utf8");

  console.log(`wrote ${outputPath} with ${rules.length} DNR rules`);
}

await main();
