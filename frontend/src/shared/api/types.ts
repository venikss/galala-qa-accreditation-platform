import type { components } from './generated';
export type ApiSchemas = components['schemas'];
export type User = ApiSchemas['UserSession'];
export interface Faculty { id: string; name: string; code: string; }
export interface Program { id: string; faculty: string; name: string; code: string; }
export interface FrameworkRecord { id: string; name?: string; title?: string; title_en?: string; title_ar?: string; version: string; kind?: string; type?: string; catalog?: FrameworkCatalog; definition?: FrameworkCatalog; }
export interface FrameworkCatalog { standards: Standard[]; titleEn?: string; titleAr?: string; }
export interface Standard { id: string; code: string; titleEn: string; titleAr: string; indicators: Indicator[]; }
export interface Indicator { id: string; code: string; titleEn: string; titleAr: string; guidanceAr?: string[]; guidanceEn?: string[]; requirements?: {id: string;labelAr: string;labelEn: string;required:boolean;inputMode: string}[]; }
export interface Study { workspace?:string; semester?:string; id: string; title: string; faculty: string; program: string | null; academic_year: string; cycle: string; framework: string; profile: string; status: string; revision: number; permissions?:{write:boolean;approve:boolean;editable_standard_ids?:string[];manage_assignments?:boolean}; metadata?: Record<string, unknown>; }
export interface EvidenceVersion {id: string; number: number; version?: number; original_name?: string; filename?: string; size?: number; sha256: string; scan_status: string; scan_attempts?:number; created_at?:string;}
export interface Evidence {generated_source?:Record<string,unknown>|null;source_record?:{id:string;workspace:string;resource:string;revision:number}|null;workspace?:string|null;revision?:number;review_state?:string;review_feedback?:string;approved_revision?:number|null;submitted_revision?:number|null;permissions?:{write:boolean;approve:boolean};id: string; study: string|null; title:string; code:string; description:string; owner?:string; issuer?:string; confidentiality:string; valid_from?:string; valid_until?:string; coverage_period?:string; versions?:EvidenceVersion[]; current_version?:EvidenceVersion|string;}
export interface ResponseRecord {permissions?:{write:boolean;approve:boolean};id: string; study:string; indicator_id:string; narrative:string; compliance:string; strengths:string; weaknesses:string; applicability_reason:string; not_applicable:boolean; revision:number; requirement_answers?:Record<string,{notes?:string;not_applicable?:boolean;reason?:string}>; evidence_links?:{id:string;evidence_version:string;requirement_id:string}[];}
export interface CourseRecord {id:string;study:string|null;workspace?:string|null;approved_revision?:number|null;submitted_revision?:number|null;review_state?:string;review_feedback?:string;permissions?:{write:boolean;approve:boolean};source_record?:{id:string;resource:string;revision:number}|null;title:string;course_code:string;payload:Record<string,unknown>;revision:number;}
export interface SelfStudySection {id:string;study:string;key:string;title:string;content:string;revision:number;}
export interface Review {id:string;study:string;indicator_id?:string;comment:string;decision?:string;created_at:string;author?:string;}
export interface ExportJob {id:string;dataset_id?:string|null;evidence_id?:string|null;study:string;kind:string;status:string;progress?:number;error?:string;download_url?:string;error_message?:string;error_code?:string;format?:string;scope?:string;artifact_sha256?:string;created_at:string;}
export type GenericRecord = Record<string, unknown> & {id:string};

export interface RecordWorkspace {id:string;faculty:string;program:string|null;academic_year:string;semester:string;permissions:{write:boolean;approve:boolean};}
