export type RiskCategory =
  | "LOW CONCERN"
  | "MODERATE CONCERN"
  | "HIGH CONCERN"
  | "CRITICAL WARNING"
  | "INSUFFICIENT INFORMATION";

export type SeverityLevel = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
export type ConfidenceLevel = "LOW" | "MEDIUM" | "HIGH";

export interface OpportunityInput {
  job_title?: string;
  company_name?: string;
  job_description?: string;
  recruitment_email?: string;
  recruiter_name?: string;
  recruiter_email?: string;
  phone_number?: string;
  website_url?: string;
  application_url?: string;
  social_url?: string;
  compensation_info?: string;
  location?: string;
  application_requirements?: string;
  payment_requirements?: string;
  message_text?: string;
  offer_letter_details?: string;
}

export interface ExtractedEvidence {
  source_type: string;
  source_label: string;
  extracted_text: string;
  extraction_status: string;
  limitations_note?: string | null;
  metadata: Record<string, unknown>;
}

export interface Finding {
  finding_id: string;
  category: string;
  severity: SeverityLevel;
  title: string;
  evidence: string;
  source: string;
  explanation: string;
  why_it_matters: string;
  confidence: ConfidenceLevel;
  recommended_action: string;
}

export interface UrlVerification {
  url_role: string;
  submitted_url: string;
  normalized_url?: string | null;
  domain?: string | null;
  https_available: boolean;
  https_note: string;
  accessible: boolean;
  status_code?: number | null;
  redirect_chain: string[];
  domain_matches_company?: boolean | null;
  domain_similarity_score?: number | null;
  careers_page_found?: boolean | null;
  extracted_title?: string | null;
  extracted_emails: string[];
  technical_flags: string[];
  error_note?: string | null;
}

export interface SourceCheck {
  source_name: string;
  target: string;
  status: string;
  detail: string;
}

export interface CompanyVerification {
  company_name?: string | null;
  official_domain?: string | null;
  verification_status: string;
  summary_statement: string;
  verified_information: string[];
  partially_verified_information: string[];
  unverified_information: string[];
  contradictory_information: string[];
  information_not_available: string[];
  sources_checked: SourceCheck[];
}

export interface ApplicationVerification {
  application_url?: string | null;
  domain_association: string;
  process_findings: string[];
  information_requested: string[];
  payment_flags: string[];
  contradictions: string[];
  verification_status: string;
  read_only_guarantee: string;
}

export interface EvidenceDistinction {
  suspicious_activity_evidence: string[];
  confirmed_factual_inconsistencies: string[];
  unverified_claims: string[];
  missing_information: string[];
}

export interface RiskAssessment {
  risk_score: number;
  risk_category: RiskCategory;
  assessment_confidence: ConfidenceLevel;
  evidence_coverage: number;
  score_methodology_note: string;
  category_breakdown: Record<string, number>;
  distinction: EvidenceDistinction;
  negated_contexts_detected: string[];
}

export interface RecommendedActions {
  should_pause_application: boolean;
  pause_reason: string;
  what_to_verify: string[];
  what_to_avoid: string[];
  what_to_ask_recruiter: string[];
  before_applying: string[];
}

export interface BeforeYouProceedItem {
  trigger: string;
  guidance: string;
  priority: string;
}

export interface BeforeYouProceed {
  personalized_guidance: BeforeYouProceedItem[];
  future_risk_indicators: string[];
  mandatory_caution_notice: string;
}

export interface MLSignal {
  model_available: boolean;
  model_version: string;
  advisory_label?: string | null;
  advisory_score?: number | null;
  top_contributing_terms: string[];
  training_origin_notice: string;
  limitation_note: string;
}

export interface AssessmentReport {
  id: string;
  created_at: string;
  opportunity_title?: string | null;
  company_name?: string | null;
  executive_summary: string;
  risk_assessment: RiskAssessment;
  findings: Finding[];
  company_verification: CompanyVerification;
  application_verification: ApplicationVerification;
  url_verifications: UrlVerification[];
  evidence_records: ExtractedEvidence[];
  recommended_actions: RecommendedActions;
  before_you_proceed: BeforeYouProceed;
  ml_signal: MLSignal;
}

export interface AssessmentSummary {
  id: string;
  created_at: string;
  opportunity_title?: string | null;
  company_name?: string | null;
  risk_score: number;
  risk_category: RiskCategory;
  assessment_confidence: ConfidenceLevel;
  evidence_coverage: number;
  findings_count: number;
}

export interface DashboardOverview {
  total_assessments: number;
  average_risk_score: number | null;
  average_evidence_coverage: number | null;
  total_findings: number;
  total_dataset_records: number;
  ml_model_ready: boolean;
  risk_distribution: Record<string, number>;
  finding_category_distribution: Record<string, number>;
  recent_assessments: AssessmentSummary[];
}

export interface DatasetStats {
  total_records: number;
  versions_count: number;
  by_origin: Record<string, number>;
  by_label: Record<string, number>;
  by_category: Record<string, number>;
  verified_companies_count: number;
  detection_rules_count: number;
}

export interface DatasetRecordItem {
  id: string;
  version_tag: string;
  external_id?: string | null;
  data_origin: string;
  label: string;
  category: string;
  title: string;
  company_name?: string | null;
  domain?: string | null;
  content_text: string;
  indicators: string[];
  source_reference: string;
  created_at: string;
}

export interface DatasetVersionItem {
  id: string;
  version_tag: string;
  name: string;
  source: string;
  license: string;
  data_origin: string;
  download_date?: string | null;
  processing_notes?: string | null;
  record_count: number;
  created_at: string;
}

export interface DetectionRuleItem {
  rule_code: string;
  category: string;
  name: string;
  description: string;
  severity: string;
  negation_aware: boolean;
  explanation: string;
  why_it_matters: string;
  recommended_action: string;
  is_active: boolean;
}
