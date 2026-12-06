// FICTITIOUS fixture data for `npm run dev:mock` and the tests. Every institution, city,
// identifier and number here is invented; none of it describes a real program.
// Shapes follow docs/api/programs-v0.md (contract v0.5) exactly.
import type {
  Accreditation,
  CefrBand,
  CipFamily,
  Completions,
  CourseDetail,
  CourseMoney,
  CourseSummary,
  Exam,
  InstitutionControl,
  ProgramDetail,
  ProgramSummary,
  RentValue,
  SourceFile,
  StemOpt,
  TuitionValue,
  VerificationStatus,
  VerifiedValue,
} from '../src/api/types.ts'

const FILE_URL = 'https://example.org/fictitious-official-file'
const LIST_URL = 'https://example.org/fictitious-stem-list.pdf'
const VERIFIED_AT = '2026-11-21'

interface FakeInstitution {
  unitid: string
  name: string
  city: string
  control: InstitutionControl
  sevp: VerificationStatus
  accreditation: VerificationStatus
  tuition: number | null
}

const INSTITUTIONS: FakeInstitution[] = [
  { unitid: '990001', name: 'Example State University', city: 'Example City', control: 'public', sevp: 'confirmed_official', accreditation: 'confirmed_official', tuition: 21480 },
  { unitid: '990002', name: 'Sample Institute of Technology', city: 'Sampleton', control: 'private_nonprofit', sevp: 'confirmed_official', accreditation: 'confirmed_official', tuition: 48900 },
  { unitid: '990003', name: 'Placeholder University at Lakeview', city: 'Lakeview Example', control: 'public', sevp: 'unknown', accreditation: 'confirmed_official', tuition: 18320 },
  { unitid: '990004', name: 'Fictional Plains College', city: 'Mocksville', control: 'private_nonprofit', sevp: 'confirmed_negative', accreditation: 'extracted_unverified', tuition: null },
  { unitid: '990005', name: 'Demo Coastal University', city: 'Port Example', control: 'public', sevp: 'confirmed_official', accreditation: 'reported_by_program', tuition: 23950 },
  { unitid: '990006', name: 'Example Hill Seminary of Data', city: 'Testburg', control: 'private_nonprofit', sevp: 'reported_by_program', accreditation: 'unknown', tuition: 36100 },
  { unitid: '990007', name: 'Mockup Career Institute', city: 'Example City', control: 'private_for_profit', sevp: 'unknown', accreditation: 'unknown', tuition: 14250 },
]

interface FakeCip {
  code: string
  title: string
  family: CipFamily
  isced: string
  stem: 'eligible' | 'not_eligible' | 'unknown'
}

const CIPS: FakeCip[] = [
  { code: '11.0701', title: 'Computer Science.', family: '11', isced: '0613', stem: 'eligible' },
  { code: '11.0401', title: 'Information Science/Studies.', family: '11', isced: '0612', stem: 'eligible' },
  { code: '11.1003', title: 'Computer and Information Systems Security/Auditing/Information Assurance.', family: '11', isced: '0612', stem: 'eligible' },
  { code: '30.7001', title: 'Data Science, General.', family: '30.70', isced: '0588', stem: 'eligible' },
  { code: '30.7101', title: 'Data Analytics, General.', family: '30.71', isced: '0588', stem: 'unknown' },
  { code: '52.1201', title: 'Management Information Systems, General.', family: '52.12', isced: '0413', stem: 'not_eligible' },
]

// Which (institution, CIP) pairs exist, as indexes into CIPS.
const OFFERINGS: number[][] = [
  [0, 1, 2, 3, 4, 5],
  [0, 2, 3, 4, 5],
  [0, 1, 3, 5],
  [0, 4, 5],
  [0, 1, 2, 3, 4, 5],
  [3, 4, 5],
  [0, 4],
]

function cipTitle(title: string): string {
  return title.replace(/\.$/, '')
}

function stemOpt(cip: FakeCip, withEvidence: boolean): StemOpt {
  if (cip.stem === 'unknown') return { value: null, status: 'unknown' }
  return {
    value: { eligible: cip.stem === 'eligible', rule_version: '2024-07-22', claim_mismatch: false },
    status: cip.stem === 'eligible' ? 'confirmed_official' : 'confirmed_negative',
    source_kind: 'official_list',
    source_url: LIST_URL,
    ...(withEvidence ? { evidence: `CIP ${cip.code} (fictitious list row)` } : {}),
    verified_at: VERIFIED_AT,
  }
}

function completions(seed: number, withEvidence: boolean): Completions {
  if (seed % 7 === 3) return { value: null, status: 'unknown' }
  const total = seed % 11 === 5 ? 0 : 18 + ((seed * 37) % 290)
  // Some rows have a total but no nonresident count: that part is unknown, never 0.
  const nonresident = seed % 9 === 4 ? null : Math.round(total * (0.35 + ((seed * 13) % 50) / 100))
  return {
    value: { total, nonresident, year: '2023-24' },
    status: 'confirmed_official',
    source_kind: 'uploaded_file',
    source_url: FILE_URL,
    ...(withEvidence ? { evidence: 'C2024_A FICTITIOUS ROW 7' } : {}),
    verified_at: VERIFIED_AT,
  }
}

/** Institution-wide average (v0.2 §1); the list omits `evidence`. */
function tuition(inst: FakeInstitution, withEvidence: boolean): TuitionValue {
  if (inst.tuition === null) return { value: null, status: 'unknown', note_code: 'institution_wide_average' }
  return {
    value: { amount: inst.tuition, currency: 'USD' },
    status: 'confirmed_official',
    source_kind: 'uploaded_file',
    source_url: FILE_URL,
    ...(withEvidence ? { evidence: 'IC2024_AY FICTITIOUS ROW 42' } : {}),
    verified_at: VERIFIED_AT,
    note_code: 'institution_wide_average',
  }
}

function summary(inst: FakeInstitution, cip: FakeCip, seed: number, detail = false): ProgramSummary {
  return {
    id: `${inst.unitid}-${cip.code.replace('.', '')}`,
    kind: 'degree',
    country: 'US',
    title: seed === 0 ? 'Master of Science in Computer Science' : cipTitle(cip.title),
    title_source: seed === 0 ? 'program_page' : 'cip_title',
    degree: "Master's",
    cip: { code: cip.code, title: cip.title, family: cip.family },
    institution: { id: inst.unitid, name: inst.name, control: inst.control },
    campus: { city: inst.city, state: 'TX' },
    stem_opt: stemOpt(cip, detail),
    flags: cip.family === '52.12' ? ['no_stem_opt_extension'] : [],
    completions: completions(seed, detail),
    graduate_tuition_nonresident: tuition(inst, detail),
    sevp_status: inst.sevp,
    accreditation_status: inst.accreditation,
    language_course: null,
    intl_authorization: null,
  }
}

function verified<T>(status: VerificationStatus, value: T | null, extra: Partial<VerifiedValue<T>> = {}): VerifiedValue<T> {
  if (status === 'unknown') return { value: null, status }
  const source: Partial<VerifiedValue<T>> =
    status === 'reported_by_program' || status === 'extracted_unverified'
      ? { source_kind: 'page', source_url: 'https://example.org/fictitious-program-page' }
      : { source_kind: 'uploaded_file', source_url: FILE_URL }
  return {
    value,
    status,
    ...source,
    evidence: status === 'extracted_unverified' ? '"Accredited by the Example Commission" (fictitious excerpt)' : 'FICTITIOUS ROW 42',
    verified_at: VERIFIED_AT,
    ...extra,
  }
}

const sha = (n: number) => n.toString(16).padStart(64, '0')
const SOURCES: SourceFile[] = [
  { source: 'ipeds_hd', file_version: 'HD2024', sha256: sha(1), uploaded_at: '2026-11-21T03:30:00Z', rows: 6 },
  { source: 'ipeds_c_a', file_version: 'C2024_A', sha256: sha(2), uploaded_at: '2026-11-21T03:31:00Z', rows: 27 },
  { source: 'ipeds_ic_ay', file_version: 'IC2024_AY', sha256: sha(3), uploaded_at: '2026-11-21T03:31:30Z', rows: 6 },
  { source: 'dhs_stem_list', file_version: '2024-07-22', sha256: sha(4), uploaded_at: '2026-11-21T03:32:00Z', rows: 5 },
  { source: 'sevp_csl', file_version: '2026-10', sha256: sha(5), uploaded_at: '2026-11-21T03:33:00Z', rows: 4 },
  { source: 'dapip', file_version: '2026-11', sha256: sha(6), uploaded_at: '2026-11-21T03:34:00Z', rows: 6 },
]

function detail(inst: FakeInstitution, cip: FakeCip, seed: number): ProgramDetail {
  const base = summary(inst, cip, seed, true)
  const { sevp_status: _sevp, accreditation_status: _acc, ...rest } = base
  return {
    ...rest,
    identifiers: [],
    cip: { ...base.cip, isced_f: cip.isced },
    institution: {
      ...base.institution,
      website: 'https://example.org/',
      identifiers: { unitid: inst.unitid, opeid: `99${inst.unitid}00` },
      accreditation:
        inst.accreditation === 'confirmed_negative'
          ? verified<Accreditation>(inst.accreditation, null)
          : verified(inst.accreditation, { accreditor: 'Example Accrediting Commission', scheme: 'us_ed_recognized', institutional: true }),
      carnegie_classification: { value: null, status: 'unknown' },
    },
    campus: {
      ...base.campus,
      locality: { country: 'US', scheme: 'us_county_fips', code: '48999', name: 'Example County' },
      sevp_campus_code: null,
      intl_authorization: verified(inst.sevp, { scheme: 'sevp', authorized: inst.sevp !== 'confirmed_negative' }),
    },
    graduate_tuition_nonresident: tuition(inst, true),
    not_yet_collected: [
      'admissions.english',
      'admissions.deadlines',
      'admissions.other_field_accepted',
      'funding',
      'cost.program_tuition',
      'immigration.i20_issued_for_program',
    ],
    sources: SOURCES,
  }
}

const PAIRS: Array<[FakeInstitution, FakeCip, number]> = []
INSTITUTIONS.forEach((inst, i) => {
  for (const c of OFFERINGS[i] ?? []) PAIRS.push([inst, CIPS[c]!, PAIRS.length])
})

export const FIXTURE_PROGRAMS: ProgramSummary[] = PAIRS.map(([inst, cip, seed]) => summary(inst, cip, seed))
export const FIXTURE_DETAILS: Record<string, ProgramDetail> = Object.fromEntries(
  PAIRS.map(([inst, cip, seed]) => {
    const d = detail(inst, cip, seed)
    return [d.id, d]
  }),
)
export const FIXTURE_SOURCES = SOURCES

// ---- English courses in Ireland (contract v0.4), all FICTITIOUS ----

const ILEP_PAGE = 'https://example.org/fictitious-ilep-page'
const TRUSTED_PAGE = 'https://example.org/fictitious-trusted-page'
const ILEP_END = {
  code: 'ie.ilep_end',
  params: { ends: 'after_second_trusted_round', scheduled: '2026-12' },
  source_url: 'https://example.org/fictitious-immigration-page',
  checked_on: '2026-11-22',
}

interface FakeCourse {
  id: string
  title: string
  provider: string
  providerNo: string
  city: string | null
  county: string | null
  list: 'ie_ilep' | 'ie_trusted'
  exam: Exam | null
  entry: CefrBand | null
  exit: CefrBand | null
  weeks: number
  hours: number
}

const COURSES: FakeCourse[] = [
  { id: 'ie-ilep-9901-0001', title: 'General English', provider: 'Example English Academy', providerNo: '9901', city: 'Dublin', county: 'D', list: 'ie_ilep', exam: 'cambridge', entry: 'A1', exit: 'B2', weeks: 25, hours: 15 },
  { id: 'ie-ilep-9901-0002', title: 'Intensive English and IELTS', provider: 'Example English Academy', providerNo: '9901', city: 'Dublin', county: 'D', list: 'ie_ilep', exam: 'ielts', entry: 'B1', exit: 'C1', weeks: 25, hours: 20 },
  { id: 'ie-ilep-9902-0001', title: 'English for Everyday Life', provider: 'Sample Language Institute', providerNo: '9902', city: 'Cork', county: 'CO', list: 'ie_ilep', exam: 'tie', entry: 'A0', exit: 'B1', weeks: 26, hours: 15 },
  { id: 'ie-ilep-9903-0001', title: 'Exam Preparation English', provider: 'Placeholder School of English', providerNo: '9903', city: 'Galway', county: 'G', list: 'ie_ilep', exam: 'trinity', entry: null, exit: null, weeks: 25, hours: 18.33 },
  { id: 'ie-ilep-9904-0001', title: 'English Plus', provider: 'Demo Two Towns College', providerNo: '9904', city: null, county: null, list: 'ie_ilep', exam: null, entry: 'A2', exit: 'B2', weeks: 25, hours: 21 },
  { id: 'ie-trusted-9950-0001', title: 'Academic English', provider: 'Example University Language Centre', providerNo: '9950', city: 'Limerick', county: 'LK', list: 'ie_trusted', exam: 'languagecert', entry: 'B1', exit: 'C2', weeks: 25, hours: 20 },
]

function listVV<T>(c: FakeCourse, value: T | null, raw: string, withEvidence: boolean): VerifiedValue<T> {
  if (value === null) return { value: null, status: 'unknown', ...(withEvidence ? { evidence: `${raw} (fictitious row)` } : {}) }
  return {
    value,
    status: 'confirmed_official',
    source_kind: 'uploaded_file',
    source_url: c.list === 'ie_ilep' ? ILEP_PAGE : TRUSTED_PAGE,
    ...(withEvidence ? { evidence: `${raw} (fictitious row)` } : {}),
    verified_at: VERIFIED_AT,
  }
}

function course(c: FakeCourse, withEvidence = false): CourseSummary {
  return {
    id: c.id,
    kind: 'language_course',
    country: 'IE',
    title: c.title,
    title_source: 'list_title',
    degree: 'language_course',
    cip: null,
    institution: { id: `ie-${c.providerNo}`, name: c.provider, control: null },
    campus: { city: c.city, state: c.county },
    stem_opt: { value: null, status: 'unknown' },
    flags: [],
    completions: { value: null, status: 'unknown' },
    graduate_tuition_nonresident: { value: null, status: 'unknown', note_code: null },
    sevp_status: 'unknown',
    accreditation_status: 'unknown',
    language_course: {
      cefr_entry: listVV(c, c.entry, 'Entry Level', withEvidence),
      cefr_exit: listVV(c, c.exit, 'Exit Level', withEvidence),
      exam: listVV(c, c.exam, 'Awarding Body', withEvidence),
      weeks: listVV(c, c.weeks, 'Duration', withEvidence),
      hours_per_week: listVV(c, c.hours, 'Hours per week', withEvidence),
      price: { value: null, status: 'unknown' },
      start_dates: [],
    },
    intl_authorization: {
      ...listVV(c, { scheme: c.list, authorized: true }, `programme ${c.id}`, withEvidence),
      notes: c.list === 'ie_ilep' ? [ILEP_END] : [],
    },
  }
}

const COURSE_SOURCES: SourceFile[] = [
  { source: 'ie_ilep', file_version: '2026-09-22', sha256: sha(7), uploaded_at: '2026-11-22T10:00:00Z', rows: 1151 },
  { source: 'ie_trusted', file_version: '2026-08', sha256: sha(8), uploaded_at: '2026-11-22T10:01:00Z', rows: 6784 },
]

const MONEY_RULES = [
  { code: 'ie.funds_living', params: { currency: 'EUR', per_year: 10000, per_month: 833, short_stay_max: 6665, short_stay_months: 8 } },
  { code: 'ie.fees_upfront', params: { currency: 'EUR', threshold: 6000 } },
  { code: 'ie.medical_insurance', params: { currency: 'EUR', travel_accident_min: 25000, travel_disease_min: 25000 } },
].map((r) => ({ ...r, source_url: 'https://example.org/fictitious-immigration-page', checked_on: '2026-11-22' }))

function funds(weeks: number | null): CourseMoney['funds'] {
  if (weeks === null) return null
  const months = Math.ceil((weeks * 12) / 52)
  if (months > 8) return null
  return { amount: months === 8 ? 6665 : 833 * months, currency: 'EUR', months, weeks, full_stay_months: 8, full_stay_amount: 6665 }
}

// Fictitious rents: county values (ie_county) and one town value (Cork City, 2 bedrooms).
const COUNTY_RENT: Record<string, Record<number, number>> = { D: { 1: 1700, 2: 2200 }, CO: { 1: 1100, 2: 1400 }, G: { 2: 1500 }, LK: { 1: 1250, 2: 1550 } }
const COUNTY_NAME: Record<string, string> = { D: 'Dublin', CO: 'Cork', G: 'Galway', LK: 'Limerick' }
const TOWN_RENT: Record<string, Record<number, number>> = { Cork: { 2: 1620 } }

function rent(c: FakeCourse): RentValue[] {
  return [1, 2, 3, 4].map((bedrooms) => {
    const town = c.city ? TOWN_RENT[c.city]?.[bedrooms] : undefined
    const county = c.county ? COUNTY_RENT[c.county]?.[bedrooms] : undefined
    const amount = town ?? county
    if (amount === undefined) return { value: null, status: 'unknown', bedrooms }
    const place = town !== undefined ? { scheme: 'ie_cso_riq02', code: `${c.city} City`, name: `${c.city} City` } : { scheme: 'ie_county', code: `IE-${c.county}`, name: COUNTY_NAME[c.county!]! }
    return {
      value: { amount, currency: 'EUR', period: '2025Q4', place },
      status: 'confirmed_official',
      source_kind: 'uploaded_file',
      source_url: 'https://example.org/fictitious-rent-table',
      evidence: `RIQ02 2025Q4: ${place.name}, ${bedrooms} bedroom(s) (fictitious)`,
      verified_at: VERIFIED_AT,
      bedrooms,
      file_version: 'RIQ02 2025Q4',
    }
  })
}

function courseDetail(c: FakeCourse): CourseDetail {
  const base = course(c, true)
  return {
    ...base,
    identifiers: [{ scheme: c.list === 'ie_ilep' ? 'ie_ilep_ref' : 'ie_trusted_ref', value: `${c.list === 'ie_trusted' ? 'TE' : ''}${c.providerNo}/0001` }],
    institution: { ...base.institution, website: null, identifiers: { ie_provider_no: c.providerNo } },
    campus: { ...base.campus, locality: c.county ? { country: 'IE', scheme: 'ie_county', code: `IE-${c.county}`, name: c.city ?? c.county } : null },
    not_yet_collected: ['language_course.price', 'language_course.start_dates'],
    sources: COURSE_SOURCES,
    money: { rules: MONEY_RULES, funds: funds(c.weeks) },
    rent: rent(c),
  }
}

export const FIXTURE_COURSES: CourseSummary[] = COURSES.map((c) => course(c))
export const FIXTURE_COURSE_DETAILS: Record<string, CourseDetail> = Object.fromEntries(COURSES.map((c) => [c.id, courseDetail(c)]))
