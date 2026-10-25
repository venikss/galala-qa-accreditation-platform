import {uiText,useLocale} from '../../i18n/ui';
function Value({value,field}:{value:unknown;field:string}){
 if(value===null||value===undefined)return null;
 if(typeof value==='boolean')return <>{uiText(value?'Yes':'No')}</>;
 if(Array.isArray(value))return <ul>{value.map((item,index)=><li key={index}><Value value={item} field={field}/></li>)}</ul>;
 if(typeof value==='object')return <dl>{Object.entries(value).map(([key,item])=><div key={key}><dt>{uiText(key)}</dt><dd dir="auto"><Value value={item} field={key}/></dd></div>)}</dl>;
 return <>{field==='layout_source'?uiText(String(value)):String(value)}</>;
}
export default function DatasetDetails({payload}:{payload:Record<string,unknown>}){
 useLocale();return <dl>{Object.entries(payload).map(([key,value])=><div key={key}><dt>{uiText(key)}</dt><dd dir="auto"><Value value={value} field={key}/></dd></div>)}</dl>;
}
