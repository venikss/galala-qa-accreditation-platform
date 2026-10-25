import {beforeEach,expect,it} from 'vitest';
import {resetPreviousLocalData} from '../utils/localDataReset';
beforeEach(()=>{localStorage.clear();sessionStorage.clear();});
it('clears only old project data and only once for the reset epoch',()=>{
 localStorage.setItem('galala-course-spec-state-v1','old');sessionStorage.setItem('galala-active-course','old-id');sessionStorage.setItem('galala-course-recovery:user:old-id','old');localStorage.setItem('i18nextLng','ar');localStorage.setItem('unrelated','retained');
 resetPreviousLocalData();expect(localStorage.getItem('galala-course-spec-state-v1')).toBeNull();expect(sessionStorage.getItem('galala-active-course')).toBeNull();expect(sessionStorage.length).toBe(0);expect(localStorage.getItem('i18nextLng')).toBe('ar');expect(localStorage.getItem('unrelated')).toBe('retained');
 sessionStorage.setItem('galala-active-course','new-id');resetPreviousLocalData();expect(sessionStorage.getItem('galala-active-course')).toBe('new-id');
});
