import { uiText, useLocale } from '../../i18n/ui';
import { ReactNode, useState } from 'react';
import { errorText } from '../api/client';
export const control = 'platform-control';
export function Card({children, className=''}:{children:ReactNode;className?:string}) {useLocale();return <section className={`platform-card ${className}`}>{children}</section>;}
export function Field({label,children,hint}:{label:string;children:ReactNode;hint?:string}) {useLocale();return <label className="platform-field"><span>{uiText(label)}</span>{children}{hint && <small>{uiText(hint)}</small>}</label>;}
export function Notice({children,kind='info'}:{children:ReactNode;kind?:'info'|'error'|'success'}) {useLocale();return <div role={kind==='error'?'alert':'status'} className={`platform-notice ${kind}`}>{children}</div>;}
export function Empty({children}:{children:ReactNode}) {useLocale();return <div className="platform-empty">{children}</div>;}
export function Badge({children}:{children:ReactNode}) {useLocale();return <span className="platform-badge">{typeof children==='string'?uiText(children):children}</span>;}
export function Heading({eyebrow,title,description,action}:{eyebrow?:string;title:string;description?:string;action?:ReactNode}) {useLocale();return <div className="platform-heading"><div>{eyebrow&&<div className="platform-eyebrow">{eyebrow}</div>}<h1>{title}</h1>{description&&<p>{description}</p>}</div>{action}</div>;}
export function AsyncButton({action,children,className='',disabled=false}:{action:()=>Promise<unknown>;children:ReactNode;className?:string;disabled?:boolean}) {useLocale(); const [busy,setBusy]=useState(false);const [error,setError]=useState('');return <span className="platform-async"><button type="button" className={`platform-button ${className}`} disabled={disabled||busy} onClick={async()=>{setBusy(true);setError('');try{await action();}catch(e){setError(errorText(e));}finally{setBusy(false);}}}>{busy ? uiText("Working…") : children}</button>{error&&<span role="alert" className="platform-inline-error">{uiText(error)}</span>}</span>;}
