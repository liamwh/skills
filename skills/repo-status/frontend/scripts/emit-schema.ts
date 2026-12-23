// Writes the JSON Schemas the Python tools validate against, from the zod source.
import { z } from 'zod';
import { AnalysisV3 } from '../src/lib/schema/analysis';
import { SnapshotV3 } from '../src/lib/schema/snapshot';

for (const [name, schema] of [['analysis', AnalysisV3], ['snapshot', SnapshotV3]] as const) {
  const json = z.toJSONSchema(schema, { target: 'draft-2020-12', io: 'input' });
  await Bun.write(new URL(`../../schemas/${name}.v3.schema.json`, import.meta.url), JSON.stringify(json, null, 1) + '\n');
}
