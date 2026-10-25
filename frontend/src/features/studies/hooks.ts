import { createContext, useContext } from 'react';
import { useQuery } from '@tanstack/react-query';
import { api } from '../../shared/api/client';
import { FrameworkCatalog, FrameworkRecord, Study } from '../../shared/api/types';
export const StudyContext = createContext<Study | null>(null);
export function useStudy(){const study=useContext(StudyContext);if(!study)throw new Error('Select a study.');return study;}
export function useStudyResource<T>(resource:string) {const study=useStudy();return useQuery({queryKey:[resource,study.id],queryFn:()=>api<T[]>(`/${resource}/?${study.workspace?'workspace':'study'}=${study.id}`),refetchInterval:resource==='evidence'?4000:false});}
export function useFramework(study:Study){return useQuery({queryKey:['framework',study.framework],queryFn:()=>api<FrameworkRecord & {catalog?:FrameworkCatalog}>(`/frameworks/${study.framework}/`)});}
export function catalogOf(record?:FrameworkRecord,profile?:string):FrameworkCatalog {const catalog=record?.catalog??record?.definition??{standards:[]};return profile==='faculty_without_postgraduate'?{...catalog,standards:catalog.standards.filter(s=>String(s.code)!=='11')}:catalog;}

export function scopePayload(scope:Study):{study?:string;workspace?:string}{return scope.workspace?{workspace:scope.id}:{study:scope.id};}
