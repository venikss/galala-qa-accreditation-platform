import {it,expect} from 'vitest';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {loadImportedState} from '../utils/derive';
import {validateState,isDocumentBlocked,type DocumentKey} from '../utils/validation';
interface Fixture {base:Record<string,unknown>;cases:{id:string;document:DocumentKey;patches:{path:(string|number)[];value:unknown}[];blocked:boolean}[]}
const fixture=JSON.parse(readFileSync(resolve(process.cwd(),'../sample-data/course-validation-cases.json'),'utf8')) as Fixture;
for(const item of fixture.cases)it(`shared API/UI validation: ${item.id}`,()=>{const data=structuredClone(fixture.base);for(const patch of item.patches){let cursor=data as Record<string|number,unknown>;for(const part of patch.path.slice(0,-1))cursor=cursor[part] as Record<string|number,unknown>;cursor[patch.path.at(-1)!]=patch.value;}const state=loadImportedState(JSON.stringify(data));expect(isDocumentBlocked(validateState(state),item.document)).toBe(item.blocked);});
