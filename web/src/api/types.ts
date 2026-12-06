// Types for API contract v0.4 (docs/api/programs-v0.md, including the "Changes in v0.x" sections). Field names follow the contract exactly.

export const VERIFICATION_STATUSES = [
  'confirmed_official',
  'reported_by_program',
  'extracted_unverified',
  'unknown',
  'confirmed_negative',
] as const

export type VerificationStatus = (typeof VERIFICATION_STATUSES)[number]

export type SourceKind = 'page' | 'official_list' | 'correspondence' | 'uploaded_file'

/** BR-02: `unknown` has `value: null` and may have no source. */
export interface VerifiedValue<T> {
  value: T | null
  status: VerificationStatus
  source_kind?: SourceKind | null
  source_url?: string | null
  evidence?: string | null
  verified_at?: string | null
}

export interface Money {
  amount: number
  currency: string
}

export const CIP_FAMILIES = ['11', '30.70', '30.71', '52.12'] as const
export type CipFamily = (typeof CIP_FAMILIES)[number]

export const STEM_FILTERS = ['eligible', 'not_eligible', 'unknown'] as const
export type StemFilter = (typeof STEM_FILTERS)[number]

export type ProgramFlag = 'no_stem_opt_extension'

export interface Cip {
  code: string
  title: string
  family: string
  isced_f?: string | null
}

/** Value of `stem_opt` (v0.1 §2). The whole field is `null`-valued when the status is `unknown`. */
export interface StemOptValue {
  eligible: boolean
  rule_version?: string | null
  claim_mismatch?: boolean
}

export type StemOpt = VerifiedValue<StemOptValue>

/** Value of `completions` (v0.1 §1). */
export interface CompletionsValue {
  total: number
  nonresident: number | null
  year: string
}

export type Completions = VerifiedValue<CompletionsValue>

/** IPEDS CONTROL 1/2/3 (v0.1 §7). */
export const INSTITUTION_CONTROLS = ['public', 'private_nonprofit', 'private_for_profit'] as const
export type InstitutionControl = (typeof INSTITUTION_CONTROLS)[number]

export interface InstitutionSummary {
  id: string
  name: string
  /** null when the official file does not say (shown as unknown, never as a type). */
  control: InstitutionControl | null
}

export interface CampusSummary {
  /** null when unknown: the UI shows the state alone. */
  city: string | null
  state: string
}

/** Codes the UI translates (v0.1 §4: no UI text in data). */
export type NoteCode = 'institution_wide_average'

export type TuitionValue = VerifiedValue<Money> & { note_code?: NoteCode | null }

/** Where a title comes from: the US CIP title, the program's own page, or an official list
 * (Irish ILEP / TrustEd) (v0.5). */
export type TitleSource = 'cip_title' | 'program_page' | 'list_title'

/** Record 0008/T13: a program is a degree or a language course (v0.4). */
export type ProgramKind = 'degree' | 'language_course'

export interface ProgramSummary {
  id: string
  kind: 'degree'
  country: string
  title: string
  title_source: TitleSource
  degree: string
  cip: Cip
  institution: InstitutionSummary
  campus: CampusSummary
  stem_opt: StemOpt
  flags: ProgramFlag[]
  completions: Completions
  /** v0.2 §1: the detail's VerifiedValue without `evidence`. */
  graduate_tuition_nonresident: TuitionValue
  sevp_status: VerificationStatus
  accreditation_status: VerificationStatus
  language_course: null
  /** Program-level authorization (Irish lists); null for US degrees (SEVP is on the campus). */
  intl_authorization: ProgramAuthorization | null
}

export interface ProgramList {
  total: number
  limit: number
  offset: number
  items: ProgramSummary[]
}

export interface Accreditation {
  accreditor: string
  scheme: string
  institutional: boolean
}

export interface IntlAuthorization {
  scheme: string
  authorized: boolean
}

/** A migration rule shown next to a value (v0.4), e.g. `ie.ilep_end`. The UI translates `code`. */
export interface RuleNote {
  code: string
  params: Record<string, unknown>
  source_url: string
  checked_on: string
}

export type ProgramAuthorization = VerifiedValue<IntlAuthorization> & { notes: RuleNote[] }

/** CEFR bands of a course's entry and exit levels; A0 is pre-A1 (as the Irish lists write it). */
export const CEFR_BANDS = ['A0', 'A1', 'A2', 'B1', 'B2', 'C1', 'C2'] as const
export type CefrBand = (typeof CEFR_BANDS)[number]

export const EXAMS = ['ielts', 'cambridge', 'trinity', 'languagecert', 'toefl', 'pte', 'duolingo', 'tie', 'other'] as const
export type Exam = (typeof EXAMS)[number]

/** Course facts (record 0008/T13), each a VerifiedValue; lists omit `evidence`. */
export interface LanguageCourse {
  cefr_entry: VerifiedValue<CefrBand>
  cefr_exit: VerifiedValue<CefrBand>
  exam: VerifiedValue<Exam>
  weeks: VerifiedValue<number>
  hours_per_week: VerifiedValue<number>
  price: VerifiedValue<Money>
  start_dates: VerifiedValue<string>[]
}

/** A language course in `GET /api/programs?kind=language_course` (v0.4). */
export interface CourseSummary {
  id: string
  kind: 'language_course'
  country: string
  title: string
  title_source: TitleSource
  degree: string
  cip: null
  institution: InstitutionSummary
  /** `state` is the local subdivision code (an Irish county), null when the lists do not say. */
  campus: { city: string | null; state: string | null }
  stem_opt: StemOpt
  flags: string[]
  completions: Completions
  graduate_tuition_nonresident: TuitionValue
  sevp_status: VerificationStatus
  accreditation_status: VerificationStatus
  language_course: LanguageCourse
  intl_authorization: ProgramAuthorization
}

export interface CourseList {
  total: number
  limit: number
  offset: number
  items: CourseSummary[]
}

export interface ProgramIdentifier {
  scheme: string
  value: string
}

/** Money a student must show for a course (record 0008/C2, v0.5): the rules with source and
 * check date, and the living funds computed from the course length (null when it is unknown). */
export interface CourseMoney {
  rules: RuleNote[]
  funds: {
    amount: number
    currency: string
    months: number
    weeks: number
    /** One course may give this many months of permission: the most that may be asked. */
    full_stay_months: number
    full_stay_amount: number
  } | null
}

export interface Rent {
  amount: number
  currency: string
  /** Quarter or fiscal year, as the source prints it: `2025Q4`. */
  period: string
  place: { scheme: string; code: string; name: string }
}

/** Average monthly rent near the campus for `bedrooms` (FR-33): the town when the official
 * table has it, else the county; unknown (never zero) when neither has a value. */
export type RentValue = VerifiedValue<Rent> & { bedrooms: number; file_version?: string | null }

export interface CourseDetail extends Omit<CourseSummary, 'institution' | 'campus'> {
  identifiers: ProgramIdentifier[]
  institution: InstitutionSummary & { website?: string | null; identifiers: Record<string, string> }
  campus: { city: string | null; state: string | null; locality?: Locality | null }
  not_yet_collected: string[]
  sources: SourceFile[]
  money?: CourseMoney | null
  rent?: RentValue[] | null
}

export interface InstitutionDetail extends InstitutionSummary {
  website?: string | null
  identifiers: Record<string, string>
  accreditation: VerifiedValue<Accreditation>
  carnegie_classification: VerifiedValue<string>
}

export interface Locality {
  country: string
  scheme: string
  code: string
  name: string
}

export interface CampusDetail extends CampusSummary {
  locality?: Locality | null
  sevp_campus_code?: string | null
  intl_authorization: VerifiedValue<IntlAuthorization>
}

/** Fixed source ids (v0.1 §5). */
export const SOURCE_IDS = [
  'ipeds_hd',
  'ipeds_c_a',
  'ipeds_ic_ay',
  'dhs_stem_list',
  'sevp_csl',
  'dapip',
  'scorecard_fos',
  'hud_fmr',
  'ie_ilep',
  'ie_trusted',
  'cso_riq02',
] as const
export type SourceId = (typeof SOURCE_IDS)[number]

/** Same shape in `GET /api/sources` and in the detail's `sources[]` (v0.1 §6). */
export interface SourceFile {
  source: SourceId
  file_version: string
  sha256: string
  uploaded_at: string
  /** null when the ingestion run did not record a row count. */
  rows: number | null
}

export interface ProgramDetail extends Omit<ProgramSummary, 'institution' | 'campus' | 'sevp_status' | 'accreditation_status'> {
  identifiers: ProgramIdentifier[]
  institution: InstitutionDetail
  campus: CampusDetail
  graduate_tuition_nonresident: TuitionValue
  not_yet_collected: string[]
  sources: SourceFile[]
}

export const SEVP_FILTERS = ['confirmed', 'unknown'] as const
export type SevpFilter = (typeof SEVP_FILTERS)[number]

export const ACCREDITED_FILTERS = ['true', 'unknown'] as const
export type AccreditedFilter = (typeof ACCREDITED_FILTERS)[number]

export const GRADUATES_FILTERS = ['true', 'false'] as const
export type GraduatesFilter = (typeof GRADUATES_FILTERS)[number]

/** v0.2 §2: sort keys. Unknown values always sort last, in both orders. */
export const SORT_KEYS = ['title', 'institution', 'city', 'tuition', 'graduates', 'nonresident_graduates', 'nonresident_share'] as const
export type SortKey = (typeof SORT_KEYS)[number]
export type SortOrder = 'asc' | 'desc'

export interface ProgramQuery {
  country?: string
  kind?: ProgramKind
  state?: string
  cip_family?: CipFamily[]
  stem?: StemFilter
  q?: string
  control?: InstitutionControl[]
  city?: string[]
  min_tuition?: number
  max_tuition?: number
  sevp?: SevpFilter
  accredited?: AccreditedFilter
  has_graduates?: GraduatesFilter
  /** Language courses (v0.4). */
  exam?: Exam[]
  cefr_entry_max?: CefrBand
  hours_min?: number
  sort?: SortKey
  order?: SortOrder
  limit?: number
  offset?: number
}

/** `GET /api/facets` (v0.2 §3): counts for the current state, other filters ignored. */
export interface StateCount {
  state: string
  name: string
  count: number
}

export interface Facets {
  country: string
  /** null: the whole country (v0.3); cities are then empty unless city names are unique (IE). */
  state: string | null
  kind_scope: ProgramKind | null
  states: StateCount[]
  total: number
  cip_family: Partial<Record<CipFamily, number>>
  control: Partial<Record<InstitutionControl, number>>
  cities: Array<{ city: string; count: number }>
  stem: Partial<Record<StemFilter, number>>
  sevp: Partial<Record<SevpFilter, number>>
  accredited: Partial<Record<AccreditedFilter, number>>
  has_graduates: Partial<Record<GraduatesFilter, number>>
  tuition: { min: number | null; max: number | null; known: number; unknown: number; currency: string }
  kind: Partial<Record<ProgramKind, number>>
  exam: Partial<Record<Exam | 'unknown', number>>
  cefr_entry: Partial<Record<CefrBand | 'unknown', number>>
  hours_per_week: { min: number | null; max: number | null; known: number; unknown: number }
}
