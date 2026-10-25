import {
  createContext,
  ReactNode,
  useContext,
  useEffect,
  useReducer,
  useState,
  useRef,
} from "react";

import { api, errorText } from "../shared/api/client";
import { CourseRecord } from "../shared/api/types";

import { STORAGE_KEY } from "../utils/constants";
import { loadImportedState, syncComputedState } from "../utils/derive";
import { createDefaultState, FullCourseData, PathSegment } from "../types/course";

type Action =
  | { type: "update"; path: PathSegment[]; value: unknown }
  | { type: "replace"; payload: FullCourseData }
  | { type: "reset" };

interface ContextValue {
  state: FullCourseData;
  updateValue: (path: PathSegment[], value: unknown) => void;
  replaceState: (payload: FullCourseData) => void;
  resetState: () => void;
  remoteCourse: CourseRecord | null;
  saveStatus: string;
  saveError: string;
  openRemoteCourse: (course: CourseRecord, discard?: boolean) => Promise<void>;
  canWrite: boolean;
  recoveryAvailable: boolean;
  recoverDraft: () => void;
  recoveryCopy: () => string | null;
  discardRecovery: () => void;
  clearPrivateDrafts: () => void;
  updateCourseEvidence: (course: CourseRecord, folder: string, additions: unknown[]) => Promise<void>;
  closeRemoteCourse: () => void;
  saveRemoteCourse: () => Promise<void>;
}

const CourseDataContext = createContext<ContextValue | null>(null);

function setDeepValue(target: unknown, path: PathSegment[], value: unknown): unknown {
  if (path.length === 0) {
    return value;
  }
  const [segment, ...rest] = path;
  const clone = (
    Array.isArray(target) ? [...target] : { ...((target ?? {}) as Record<string, unknown>) }
  ) as Record<string | number, unknown>;
  const currentValue = clone[segment];
  clone[segment] = rest.length === 0 ? value : setDeepValue(currentValue, rest, value);
  return clone;
}

function reducer(state: FullCourseData, action: Action): FullCourseData {
  switch (action.type) {
    case "update":
      return syncComputedState(
        setDeepValue(state, action.path, action.value) as FullCourseData,
      );
    case "replace":
      return syncComputedState(action.payload);
    case "reset":
      return syncComputedState(createDefaultState());
    default:
      return state;
  }
}

function loadInitialState(): FullCourseData {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? loadImportedState(raw) : syncComputedState(createDefaultState());
  } catch {
    return syncComputedState(createDefaultState());
  }
}

export function CourseDataProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(reducer, undefined, loadInitialState);

  const [remoteCourse, setRemoteCourse] = useState<CourseRecord | null>(null);
  const [saveStatus, setSaveStatus] = useState("Local browser draft");
  const [saveError, setSaveError] = useState("");
  const [saveTick, setSaveTick] = useState(0);
  const remoteRef = useRef<CourseRecord | null>(null);
  const lastSaved = useRef("");
  const saving = useRef(false);
  const openRequest=useRef(0);
  const stateRef = useRef(state);
  stateRef.current = state;

  const canWrite = !remoteCourse || (!remoteCourse.source_record&&remoteCourse.permissions?.write !== false);
  const [recoveryAvailable,setRecoveryAvailable]=useState(false);
  const recoveryKey=(id:string)=>`galala-course-recovery:${sessionStorage.getItem("galala-user-id")||"session"}:${id}`;
  function persistRecovery(course:CourseRecord,payload:FullCourseData){
    if(course.source_record||course.permissions?.write===false)return;
    try{sessionStorage.setItem(recoveryKey(course.id),JSON.stringify({revision:course.revision,payload}));}catch{/* The navigation guard and download remain available. */}
  }
  async function openRemoteCourse(course: CourseRecord, discard=false) {
    const request=++openRequest.current;
    if(!discard){while(remoteRef.current&&JSON.stringify(stateRef.current)!==lastSaved.current&&remoteRef.current.permissions?.write!==false&&!remoteRef.current.source_record){await saveRemoteCourse();if(request!==openRequest.current)return;}}
    if(request!==openRequest.current)return;
    if(discard)sessionStorage.removeItem(recoveryKey(course.id));
    const payload = loadImportedState(JSON.stringify(course.payload));
    sessionStorage.setItem("galala-active-course",course.id);
    remoteRef.current = course;
    lastSaved.current = JSON.stringify(payload);
    stateRef.current=payload;
    setRemoteCourse(course);
    dispatch({type:"replace",payload});
    setSaveStatus(`Saved revision ${course.revision}`);
    setSaveError("");
    setRecoveryAvailable(!course.source_record&&course.permissions?.write!==false && !!sessionStorage.getItem(recoveryKey(course.id)));
  }
  function clearPrivateDrafts(){
    openRequest.current++;remoteRef.current=null;setRemoteCourse(null);
    for(let index=sessionStorage.length-1;index>=0;index--){const key=sessionStorage.key(index);if(key?.startsWith("galala-course-recovery:"))sessionStorage.removeItem(key);}
    sessionStorage.removeItem("galala-active-course");
    localStorage.removeItem(STORAGE_KEY);
    const blank=syncComputedState(createDefaultState());stateRef.current=blank;dispatch({type:"replace",payload:blank});
    setRecoveryAvailable(false);
  }
  function closeRemoteCourse() {
    openRequest.current++;
    if(remoteRef.current && JSON.stringify(stateRef.current)!==lastSaved.current)persistRecovery(remoteRef.current,stateRef.current);
    sessionStorage.removeItem("galala-active-course");
    remoteRef.current = null;
    setRemoteCourse(null);
    dispatch({type:"replace",payload:loadInitialState()});
    setSaveStatus("Local browser draft");
    setSaveError("");
  }
  function recoveryCopy(){const course=remoteRef.current;return course&&!course.source_record&&course.permissions?.write!==false?sessionStorage.getItem(recoveryKey(course.id)):null;}
  function recoverDraft(){
    const course=remoteRef.current;if(!course||course.source_record||course.permissions?.write===false)return;
    try{const saved=JSON.parse(sessionStorage.getItem(recoveryKey(course.id))||"null");
      if(saved?.revision!==course.revision){setSaveError("Recovery belongs to an older revision. Download it and reconcile before replacing current content.");return;}
      const payload=loadImportedState(JSON.stringify(saved.payload));stateRef.current=payload;dispatch({type:"replace",payload});setRecoveryAvailable(false);
    }catch{setSaveError("Could not recover this draft.");}
  }
  function discardRecovery(){const course=remoteRef.current;if(course)sessionStorage.removeItem(recoveryKey(course.id));setRecoveryAvailable(false);}
  async function saveRemoteCourse() {
    const course = remoteRef.current;
    if (!course || course.source_record || course.permissions?.write===false) return;
    if(saving.current){await new Promise(resolve=>window.setTimeout(resolve,50));return saveRemoteCourse();}
    const payload = stateRef.current;
    const serialized = JSON.stringify(payload);
    if (serialized === lastSaved.current) return;
    persistRecovery(course,payload);
    saving.current = true;
    setSaveStatus("Saving…");setSaveError("");
    try {
      const updated = await api<CourseRecord>(`/courses/${course.id}/`, {
        method:"PATCH",headers:{"If-Match":String(course.revision)},
        body:JSON.stringify({payload,title:payload.course_info.course_name||course.title,course_code:payload.course_info.course_code||course.course_code}),
      });
      if (remoteRef.current?.id === course.id) {
        remoteRef.current=updated;setRemoteCourse(updated);lastSaved.current=serialized;
        if(JSON.stringify(stateRef.current)===serialized)sessionStorage.removeItem(recoveryKey(course.id));
        setSaveStatus(`Saved revision ${updated.revision}`);setSaveTick(t=>t+1);
      }
    } catch(error) {
      setSaveError(errorText(error));setSaveStatus("Save failed — changes remain in this tab");throw error;
    } finally {saving.current=false;}
  }
  async function updateCourseEvidence(course:CourseRecord,folder:string,additions:unknown[]){
    if(course.permissions?.write===false)throw new Error("This course is read-only.");
    if(remoteRef.current?.id===course.id){
      const current=stateRef.current._supporting_evidence?.[folder]??[];
      const merged=[...current,...additions].filter((value,index,all)=>all.findIndex(other=>(other as {version_id:string}).version_id===(value as {version_id:string}).version_id)===index);
      const payload=syncComputedState(setDeepValue(stateRef.current,["_supporting_evidence",folder],merged) as FullCourseData);
      stateRef.current=payload;dispatch({type:"replace",payload});await saveRemoteCourse();return;
    }
    const original=await api<CourseRecord>(`/courses/${course.id}/`);
    const payload=loadImportedState(JSON.stringify(original.payload));
    const current=payload._supporting_evidence?.[folder]??[];
    const merged=[...current,...additions].filter((value,index,all)=>all.findIndex(other=>(other as {version_id:string}).version_id===(value as {version_id:string}).version_id)===index);
    await api(`/courses/${course.id}/`,{method:"PATCH",headers:{"If-Match":String(original.revision)},body:JSON.stringify({payload:setDeepValue(payload,["_supporting_evidence",folder],merged)})});
  }
  useEffect(()=>{
    const guard=(event:BeforeUnloadEvent)=>{if(remoteRef.current&&JSON.stringify(stateRef.current)!==lastSaved.current){persistRecovery(remoteRef.current,stateRef.current);event.preventDefault();event.returnValue="";}};
    window.addEventListener("beforeunload",guard);return()=>window.removeEventListener("beforeunload",guard);
  },[]);
  useEffect(() => {
    if(remoteCourse) {
      if(!canWrite||JSON.stringify(state)===lastSaved.current) return;
      persistRecovery(remoteCourse,state);setSaveStatus("Unsaved changes");
      const timer=window.setTimeout(()=>{void saveRemoteCourse().catch(()=>{});},900);
      return ()=>window.clearTimeout(timer);
    }
    const timer=window.setTimeout(()=>{
      try {window.localStorage.setItem(STORAGE_KEY,JSON.stringify(state));}
      catch(error){setSaveError(errorText(error));setSaveStatus("Browser save failed");}
    },500);
    return ()=>window.clearTimeout(timer);
  },[state,remoteCourse?.id,saveTick,canWrite]);
  function change(action:Action){
    if(remoteRef.current?.source_record||remoteRef.current?.permissions?.write===false)return;
    const next=reducer(stateRef.current,action);stateRef.current=next;dispatch({type:"replace",payload:next});
  }

  const value: ContextValue = {
    state,remoteCourse,saveStatus,saveError,openRemoteCourse,closeRemoteCourse,saveRemoteCourse,canWrite,recoveryAvailable,recoverDraft,recoveryCopy,discardRecovery,clearPrivateDrafts,updateCourseEvidence,
    updateValue: (path, valueToSet) => change({ type: "update", path, value: valueToSet }),
    replaceState: (payload) => change({ type: "replace", payload }),
    resetState: () => change({ type: "reset" }),
  };

  return <CourseDataContext.Provider value={value}>{children}</CourseDataContext.Provider>;
}

export function useOptionalCourseData(){return useContext(CourseDataContext);}

export function useCourseData() {
  const value = useContext(CourseDataContext);
  if (!value) {
    throw new Error("useCourseData must be used within CourseDataProvider");
  }
  return value;
}
