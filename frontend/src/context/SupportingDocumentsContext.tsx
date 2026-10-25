import { createContext, ReactNode, useContext, useState, useEffect, useRef } from "react";

import { useCourseData } from "./CourseDataContext";
import { api, errorText } from "../shared/api/client";
import { CourseRecord, Evidence } from "../shared/api/types";
import { SupportingEvidenceReference } from "../types/course";

import {
  createEmptySupportingUploadMap,
  SupportingFolderId,
  SupportingUploadMap,
} from "../utils/supportingDocuments";

interface SupportingDocumentsContextValue {
  uploads: SupportingUploadMap;
  fileStates: Record<string,string>;
  pendingFiles: number;
  retryFiles: () => void;
  failures: {folder:SupportingFolderId;file:File;message:string;course?:CourseRecord}[];
  addFiles: (folderId: SupportingFolderId, files: FileList | File[]) => void;
  removeFile: (folderId: SupportingFolderId, fileIndex: number | string) => void;
  clearFolder: (folderId: SupportingFolderId) => void;
  error: string;
  uploading: boolean;
  totalFiles: number;
  populatedFolders: number;
}

const SupportingDocumentsContext = createContext<SupportingDocumentsContextValue | null>(null);

export function SupportingDocumentsProvider({ children }: { children: ReactNode }) {
  const [uploads, setUploads] = useState<SupportingUploadMap>(createEmptySupportingUploadMap);
  const {state, remoteCourse,updateValue,updateCourseEvidence,canWrite}=useCourseData();
  const currentCourse=useRef(remoteCourse);currentCourse.current=remoteCourse;
  const visibleReferences=useRef<Record<string,string[]>>({});
  const [fileStates,setFileStates]=useState<Record<string,string>>({});
  const [failures,setFailures]=useState<{folder:SupportingFolderId;file:File;message:string;course?:CourseRecord}[]>([]);
  const [pendingFiles,setPendingFiles]=useState(0);
  const [error,setError]=useState("");
  const [uploading,setUploading]=useState(false);
  const references=state._supporting_evidence;
  useEffect(()=>{
    if(!remoteCourse){setUploads(createEmptySupportingUploadMap());setPendingFiles(0);setFileStates({});return;}
    let active=true;
    setError("");
    setUploads(createEmptySupportingUploadMap());
    let timer:ReturnType<typeof setTimeout>|undefined;
    const cache=new Map<string,File>();
    const load=async()=>{
      let pending=false;
      const messages:string[]=[];
      const states:Record<string,string>={};
      const visible:Record<string,string[]>={};
      let pendingCount=0;
      const assets=new Map<string,Promise<Evidence>>();
      const entries=await Promise.all(Object.entries(references??{}).map(async([folder,refs])=>{
        visible[folder]=[];
        const files=await Promise.all(refs.map(async ref=>{
          if(cache.has(ref.version_id)){states[ref.version_id]="accepted";return cache.get(ref.version_id)!;}
          try {
            if(!assets.has(ref.evidence_id))assets.set(ref.evidence_id,api<Evidence>(`/evidence/${ref.evidence_id}/`));
            const asset=await assets.get(ref.evidence_id)!;
            const version=asset.versions?.find(item=>item.id===ref.version_id);
            states[ref.version_id]=version?.scan_status||"unavailable";
            if(version?.scan_status!=="accepted"){
              pendingCount++;
              if(version?.scan_status==="pending"||(version?.scan_status==="error"&&(version.scan_attempts??0)<5)){
                pending=true;
                messages.push(`${ref.name}: waiting for the evidence scanner.`);
              } else messages.push(`${ref.name}: unavailable. Check the evidence library.`);
              return null;
            }
            const response=await fetch(`/api/v1/evidence/${ref.evidence_id}/download/?version=${ref.version_id}`,{credentials:"same-origin"});
            if(!response.ok)throw new Error(`Could not load ${ref.name}. Check the evidence library.`);
            const file=new File([await response.blob()],ref.name,{type:ref.mime});
            cache.set(ref.version_id,file);
            return file;
          } catch(e){states[ref.version_id]="unavailable";pendingCount++;messages.push(errorText(e));return null;}
        }));
        visible[folder]=refs.filter((_,index)=>files[index]!==null).map(ref=>ref.version_id);
        return [folder,files.filter((file):file is File=>file!==null)] as const;
      }));
      if(active){
        visibleReferences.current=visible;setFileStates(states);setPendingFiles(pendingCount);
        setUploads({...createEmptySupportingUploadMap(),...Object.fromEntries(entries)});
        setError(messages.join(" "));
        if(pending)timer=setTimeout(()=>void load(),3000);
      }
    };
    void load();
    return ()=>{active=false;if(timer)clearTimeout(timer);};
  },[remoteCourse?.id,JSON.stringify(references)]);

  function addFiles(folderId: SupportingFolderId, files: FileList | File[], retryCourse?:CourseRecord) {
    const nextFiles = Array.from(files);
    if (!nextFiles.length||!canWrite) return;
    if(!remoteCourse){setUploads(current=>({...current,[folderId]:[...(current[folderId]??[]),...nextFiles]}));return;}
    if(uploading){setError("Wait for the current upload to complete.");return;}
    const initiatingCourse=retryCourse||remoteCourse;
    setUploading(true);setError("");
    setFailures(current=>current.filter(item=>!nextFiles.includes(item.file)));
    void (async()=>{
      const errors:string[]=[];
      for(const file of nextFiles){
        let registered:SupportingEvidenceReference|undefined;
        try{
          const form=new FormData();form.set(initiatingCourse.workspace?"workspace":"study",initiatingCourse.workspace||initiatingCourse.study||"");form.set("title",file.name);form.set("code",`COURSE-${initiatingCourse.course_code}-${crypto.randomUUID().slice(0,8)}`);form.set("file",file);
          const evidence=await api<Evidence>("/evidence/",{method:"POST",body:form});
          const version=evidence.versions?.[0];
          if(!version)throw new Error("The server did not return an evidence version.");
          registered={evidence_id:evidence.id,version_id:version.id,name:file.name,mime:file.type};
          if(currentCourse.current?.id===initiatingCourse.id&&version.scan_status!=="accepted")setPendingFiles(count=>count+1);
          await updateCourseEvidence(initiatingCourse,folderId,[registered]);
        }catch(e){
          const message=errorText(e);errors.push(`${file.name}: ${message}`);
          // Keep a registered reference for retry without uploading a duplicate.
          if(registered){const ref=registered;setFailures(current=>[...current,{folder:folderId,file,course:initiatingCourse,message:`${message} (${ref.evidence_id})`}]);attachmentRetries.current.set(file,()=>updateCourseEvidence(initiatingCourse,folderId,[ref]));}
          else setFailures(current=>[...current,{folder:folderId,file,message,course:initiatingCourse}]);
        }
      }
      setError(errors.join(" "));
    })().finally(()=>setUploading(false));
  }
  const attachmentRetries=useRef(new Map<File,()=>Promise<void>>());
  function retryFiles(){
    if(uploading||!failures.length)return;
    const pending=[...failures];setFailures([]);setError("");
    const first=pending[0];
    const registered=attachmentRetries.current.get(first.file);
    if(registered){setUploading(true);void registered().then(()=>attachmentRetries.current.delete(first.file)).catch(e=>{setFailures(pending);setError(errorText(e));}).finally(()=>setUploading(false));setFailures(pending.slice(1));}
    else {setFailures(pending.slice(1));addFiles(first.folder,[first.file],first.course);}
  }
  function removeFile(folderId: SupportingFolderId, fileIndex: number|string) {
    if(!canWrite)return;
    if(remoteCourse){
      const versionId=typeof fileIndex==="string"?fileIndex:visibleReferences.current[folderId]?.[fileIndex];
      if(!versionId)return;
      updateValue(["_supporting_evidence",folderId],(references?.[folderId]??[]).filter(ref=>ref.version_id!==versionId));
    }
    if(typeof fileIndex==="number")setUploads(current=>({...current,[folderId]:(current[folderId]??[]).filter((_,index)=>index!==fileIndex)}));
  }
  function clearFolder(folderId: SupportingFolderId) {
    if(!canWrite)return;
    if(remoteCourse)updateValue(["_supporting_evidence",folderId],[]);
    setUploads(current=>({...current,[folderId]:[]}));
  }

  const totalFiles = remoteCourse?Object.values(references??{}).reduce((sum,refs)=>sum+refs.length,0):Object.values(uploads).reduce((sum, files) => sum + (files?.length ?? 0), 0);
  const populatedFolders = remoteCourse?Object.values(references??{}).filter(refs=>refs.length>0).length:Object.values(uploads).filter((files) => (files?.length ?? 0) > 0).length;

  return (
    <SupportingDocumentsContext.Provider
      value={{ error, uploading, uploads, fileStates,pendingFiles,failures,retryFiles, addFiles, removeFile, clearFolder, totalFiles, populatedFolders }}
    >
      {children}
    </SupportingDocumentsContext.Provider>
  );
}

export function useSupportingDocuments() {
  const value = useContext(SupportingDocumentsContext);
  if (!value) {
    throw new Error("useSupportingDocuments must be used within SupportingDocumentsProvider");
  }
  return value;
}
