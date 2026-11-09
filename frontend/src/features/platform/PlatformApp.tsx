import { uiText, useLocale } from '../../i18n/ui';
import { Component, ErrorInfo, ReactNode, useEffect, useState, lazy, Suspense } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Link, Navigate, NavLink, Route, Routes, useLocation, useParams } from 'react-router-dom';
import { BookOpen, Building2, LayoutDashboard } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api, csrf, errorText, PlatformError, post } from '../../shared/api/client';
import { CourseRecord, Study, User } from '../../shared/api/types';
import { Card, Empty, Notice } from '../../shared/ui/Elements';
import { useCourseData } from '../../context/CourseDataContext';
import { QAWorkspaceProvider } from '../../context/QAWorkspaceContext';
const LegacyApp=lazy(()=>import('../../LegacyApp'));
import Login from '../identity/Login';
const Account=lazy(()=>import('../identity/Account'));
const PasswordRecovery=lazy(()=>import('../identity/PasswordRecovery'));
import Notifications,{NotificationLink} from '../notifications/Notifications';
const Home=lazy(()=>import('../records/Home'));
const Records=lazy(()=>import('../records/Records'));
const Preparation=lazy(()=>import('../studies/Preparation'));
const StudyList=lazy(()=>import('../studies/StudyList'));
const Overview=lazy(()=>import('../studies/Overview'));
const Standards=lazy(()=>import('../studies/Standards'));
import { StudyContext } from '../studies/hooks';
const EvidenceLibrary=lazy(()=>import('../evidence/EvidenceLibrary'));
const CourseFiles=lazy(()=>import('../course-files/CourseFiles'));
const SelfStudy=lazy(()=>import('../self-study/SelfStudy'));
const Reviews=lazy(()=>import('../reviews/Reviews'));
const AcademicData=lazy(()=>import('../academic-data/AcademicData'));
const Metrics=lazy(()=>import('../metrics/Metrics'));
const Improvement=lazy(()=>import('../improvement/Improvement'));
const Publishing=lazy(()=>import('../publishing/Publishing'));
const Organization=lazy(()=>import('../organization/Organization'));
import { useLabels } from './i18n';
import './platform.css';
import { StudyNavigation } from './WorkspaceNavigation';
const coursePaths=['/course-info','/clos','/schedule','/assessment','/resources','/course-matrix','/teaching-matrix','/assessment-matrix','/blueprint','/course-report','/supporting-documents','/generate'];

export default function PlatformApp(){useLocale();const location=useLocation();if(['/forgot-password','/reset-password'].includes(location.pathname))return <Suspense fallback={<Empty>{uiText('Loading…')}</Empty>}><div className="platform"><PasswordRecovery confirm={location.pathname==='/reset-password'}/></div></Suspense>;return <PlatformBoundary><Suspense fallback={<div className="platform platform-content"><Empty>{uiText("Loading workspace…")}</Empty></div>}><AuthenticatedApp/></Suspense></PlatformBoundary>;}
function AuthenticatedApp(){useLocale();const {ar,label}=useLabels();const{i18n}=useTranslation();const qc=useQueryClient();const location=useLocation();const {remoteCourse,openRemoteCourse,closeRemoteCourse,clearPrivateDrafts}=useCourseData();const [restoreError,setRestoreError]=useState('');const me=useQuery({queryKey:['me'],queryFn:()=>api<User>('/auth/me/'),retry:false,staleTime:60000});
useEffect(()=>{document.documentElement.dir=ar?'rtl':'ltr';document.documentElement.lang=ar?'ar':'en';},[ar]);
useEffect(()=>{if(!me.data)return;sessionStorage.setItem("galala-user-id",me.data.id);if(remoteCourse)return;const id=sessionStorage.getItem('galala-active-course');if(!id)return;let active=true;void api<CourseRecord>(`/courses/${id}/`).then(c=>{if(active)return openRemoteCourse(c);}).catch(e=>{sessionStorage.removeItem('galala-active-course');if(active)setRestoreError(errorText(e));});return()=>{active=false;};},[me.data,remoteCourse?.id]);
if(me.isPending)return <div className="platform"><div className="platform-content"><Empty>{label('Loading…')}</Empty></div></div>;
if(me.error){if(me.error instanceof PlatformError&&[401,403].includes(me.error.status))return <div className="platform" dir={ar?'rtl':'ltr'}><Login onSuccess={async()=>{closeRemoteCourse();qc.removeQueries({predicate:q=>q.queryKey[0]!=='me'});await me.refetch();}}/></div>;return <div className="platform platform-content"><Notice kind="error">{uiText("The platform API is unavailable: ")}{uiText(errorText(me.error))}</Notice><button className="platform-button" onClick={()=>void me.refetch()}>{uiText("Reconnect")}</button></div>;}
const user=me.data!;
const courseRoute=coursePaths.includes(location.pathname);
const header=<header className="platform-top">
  <Link to="/home" className="platform-brand"><img src="/GREEN.png" alt={uiText('Galala University')}/><div><strong>{label('Quality assurance')}</strong><small>{uiText('Evidence · Accreditation · Self-study')}</small></div></Link>
  <nav className="platform-primary-nav" aria-label={uiText('Main navigation')}>
    <NavLink to="/home"><LayoutDashboard size={17} aria-hidden="true"/>{uiText('My work')}</NavLink>
    <Link to="/records/courses" className={location.pathname.startsWith('/records/')||courseRoute?'active':undefined} aria-current={location.pathname.startsWith('/records/')||courseRoute?'page':undefined}><BookOpen size={17} aria-hidden="true"/>{uiText('Academic records')}</Link>
    <NavLink to="/studies"><Building2 size={17} aria-hidden="true"/>{uiText('Studies')}</NavLink>
    {user.is_staff&&<NavLink to="/organization">{label('Organization')}</NavLink>}
  </nav>
  <div className="platform-top-actions"><span className="platform-current-user">{user.first_name||user.username}</span><NotificationLink/><Link to="/account">{uiText('My account')}</Link><button onClick={()=>void i18n.changeLanguage(ar?'en':'ar')}>{ar?uiText('English'):uiText('العربية')}</button><button onClick={async()=>{await csrf();await post('/auth/logout/',{});closeRemoteCourse();clearPrivateDrafts();sessionStorage.removeItem('galala-user-id');qc.clear();window.location.assign('/home');}}>{label('Sign out')}</button></div>
</header>;
if(courseRoute&&!remoteCourse)return <div className="platform" dir={ar?'rtl':'ltr'}>{header}<main className="platform-content"><Card><h1>{uiText('Select a saved course file')}</h1><p className="platform-help">{sessionStorage.getItem('galala-active-course')?uiText('Loading the selected course…'):uiText('Open Academic records and select a course offering to continue.')}</p>{restoreError&&<Notice kind="error">{uiText(restoreError)}</Notice>}<Link className="platform-button" to="/records/courses">{uiText('Open course records')}</Link></Card></main></div>;
if(courseRoute)return <div className="platform" dir={ar?'rtl':'ltr'}>{header}<QAWorkspaceProvider>{restoreError&&<Notice kind="error">{uiText(restoreError)}</Notice>}<LegacyApp/></QAWorkspaceProvider></div>;
return <div className="platform" dir={ar?'rtl':'ltr'}>{header}<div className="platform-body platform-body--focused"><main className="platform-content">{restoreError&&<Notice kind="error">{uiText(restoreError)}</Notice>}<Routes><Route path="/home" element={<Home/>}/><Route path="/records/*" element={<Records/>}/><Route path="/studies" element={<StudyList/>}/><Route path="/studies/:studyId/*" element={<StudyFrame/>}/><Route path="/account" element={<Account/>}/><Route path="/notifications" element={<Notifications/>}/><Route path="/organization" element={user.is_staff?<Organization currentUserId={user.id} canManageAdministrators={user.is_superuser}/>:<Notice kind="error">{uiText('Platform administrator access is required.')}</Notice>}/><Route path="*" element={<Navigate to="/home" replace/>}/></Routes></main></div></div>;
}
function StudyFrame(){useLocale();const{studyId}=useParams();const qc=useQueryClient();useEffect(()=>{const changed=()=>{void qc.invalidateQueries({queryKey:['study',studyId]});void qc.invalidateQueries({queryKey:['readiness',studyId]});void qc.invalidateQueries({queryKey:['studies']});};window.addEventListener('galala:changed',changed);return()=>window.removeEventListener('galala:changed',changed);},[studyId,qc]);const study=useQuery({queryKey:['study',studyId],queryFn:()=>api<Study>(`/studies/${studyId}/`)});if(study.isPending)return <Empty>{uiText("Loading study…")}</Empty>;if(study.error)return <Notice kind="error">{uiText(errorText(study.error))}</Notice>;if(!study.data)return null;return <StudyContext.Provider key={studyId} value={study.data}><StudyNavigation study={study.data}/><Routes><Route index element={<Overview/>}/><Route path="preparation" element={<Preparation/>}/><Route path="standards" element={<Standards/>}/><Route path="indicators/:indicatorId" element={<Standards/>}/><Route path="evidence" element={<EvidenceLibrary/>}/><Route path="courses" element={<CourseFiles/>}/><Route path="self-study" element={<SelfStudy/>}/><Route path="reviews" element={<Reviews/>}/><Route path="academic-data" element={<AcademicData/>}/><Route path="metrics" element={<Metrics/>}/><Route path="improvement" element={<Improvement/>}/><Route path="publishing" element={<Publishing/>}/><Route path="*" element={<Navigate to={`/studies/${studyId}`} replace/>}/></Routes></StudyContext.Provider>;}
class PlatformBoundary extends Component<{children:ReactNode},{error:string}>{state={error:''};static getDerivedStateFromError(error:Error){return{error:error.message};}componentDidCatch(error:Error,info:ErrorInfo){console.error('Platform rendering failure',error,info.componentStack);}render(){return this.state.error?<div className="platform platform-content"><Card><h1>{uiText("This view could not be displayed.")}</h1><Notice kind="error">{uiText(this.state.error)}</Notice><a className="platform-button" href="/studies">{uiText("Return to studies")}</a></Card></div>:this.props.children;}}
