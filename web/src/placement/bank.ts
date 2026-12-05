// Placement reference data bundled with the page: the official CEFR test tables (BR-20).
// The items come from the API, a new form per attempt (record 0011).
import mappingsCsv from '../../../data/reference/cefr_test_mappings.csv?raw'
import { parseMappings, type MappingRow } from './score'

/** The paragraphs of a passage (separated by newlines). */
export function paragraphs(p: { text: string }): string[] {
  return p.text.split(/\n+/).map((x) => x.trim()).filter(Boolean)
}

export const MAPPINGS: MappingRow[] = parseMappings(mappingsCsv)
