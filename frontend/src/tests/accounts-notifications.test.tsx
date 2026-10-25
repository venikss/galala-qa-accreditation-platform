import {StrictMode} from 'react';
import {cleanup,render,screen,waitFor,within} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {QueryClient,QueryClientProvider} from '@tanstack/react-query';
import {MemoryRouter} from 'react-router-dom';
import {afterEach,beforeEach,it,expect,vi} from 'vitest';
import Organization from '../features/organization/Organization';
import Account from '../features/identity/Account';
import PasswordRecovery from '../features/identity/PasswordRecovery';
import Notifications from '../features/notifications/Notifications';
import i18n from '../i18n';
const accounts=[{id:'self',username:'admin',first_name:'Admin',last_name:'',email:'admin@example.invalid',is_active:true,is_staff:true,is_superuser:true},{id:'other',username:'author',first_name:'Author',last_name:'',email:'author@example.invalid',is_active:true,is_staff:false,is_superuser:false}];
function show(child:React.ReactNode){return render(<QueryClientProvider client={new QueryClient({defaultOptions:{queries:{retry:false}}})}><MemoryRouter>{child}</MemoryRouter></QueryClientProvider>);}
function response(data:unknown,status=200){return new Response(status===204?null:JSON.stringify(data),{status});}
beforeEach(async()=>{await i18n.changeLanguage('en');window.history.replaceState(null,'','/');});
afterEach(()=>{cleanup();vi.unstubAllGlobals();});
it('protects the current administrator and requires confirmation before deactivation or granting global access',async()=>{
 const writes:{url:string;data:unknown}[]=[];
 vi.stubGlobal('fetch',vi.fn(async(url:string,init?:RequestInit)=>{if(url.includes('/csrf/'))return response({csrfToken:'test'});if(init?.method&&init.method!=='GET'){writes.push({url,data:JSON.parse(String(init.body))});return response({});}return response(url.endsWith('/users/')?accounts:[]);}));
 const user=userEvent.setup();show(<Organization currentUserId="self" canManageAdministrators/>);
 const self=await screen.findByText('admin');expect(within(self.closest('tr')!).getByRole('button',{name:'Deactivate account'})).toBeDisabled();
 const row=within(screen.getByText('author').closest('tr')!);await user.click(row.getByRole('button',{name:'Deactivate account'}));expect(writes).toHaveLength(0);await user.click(row.getByRole('button',{name:'Confirm deactivation'}));await waitFor(()=>expect(writes[0]).toEqual({url:'/api/v1/users/other/',data:{is_active:false}}));
 await user.click(screen.getByRole('button',{name:'Grant administrator'}));expect(writes).toHaveLength(1);await user.click(screen.getByRole('button',{name:'Confirm grant administrator'}));await waitFor(()=>expect(writes[1]).toEqual({url:'/api/v1/users/other/administrator/',data:{is_staff:true}}));
});
it('edits an existing membership and filters programs by faculty',async()=>{
 const writes:unknown[]=[];
 vi.stubGlobal('fetch',vi.fn(async(url:string,init?:RequestInit)=>{if(url.includes('/csrf/'))return response({csrfToken:'test'});if(init?.method==='PATCH'){writes.push(JSON.parse(String(init.body)));return response({});}return response(url.endsWith('/users/')?accounts:url.endsWith('/faculties/')?[{id:'f1',name:'Engineering',code:'ENG'},{id:'f2',name:'Science',code:'SCI'}]:url.endsWith('/programs/')?[{id:'p1',name:'Computing',faculty:'f1'},{id:'p2',name:'Biology',faculty:'f2'}]:[{id:'m1',user:'other',faculty:'f1',program:'p1',role:'author'}]);}));
 const user=userEvent.setup();show(<Organization currentUserId="self"/>);await user.click(screen.getByRole('tab',{name:'Memberships'}));await user.click(await screen.findByRole('button',{name:'Edit access'}));expect(screen.getByLabelText('User')).toBeDisabled();expect(within(screen.getByLabelText('Program')).queryByText('Biology')).not.toBeInTheDocument();await user.selectOptions(screen.getByLabelText('Faculty'),'f2');await user.selectOptions(screen.getByLabelText('Program'),'p2');await user.selectOptions(screen.getByLabelText('Role'),'reviewer');await user.click(screen.getByRole('button',{name:'Save changes'}));await waitFor(()=>expect(writes[0]).toEqual({user:'other',faculty:'f2',program:'p2',role:'reviewer'}));
});
it('checks password confirmation locally and sends current password only to the change endpoint',async()=>{
 const writes:{url:string;data:unknown}[]=[];
 vi.stubGlobal('fetch',vi.fn(async(url:string,init?:RequestInit)=>{if(url.includes('/csrf/'))return response({csrfToken:'test'});if(init?.method==='POST'){writes.push({url,data:JSON.parse(String(init.body))});return response(null,204);}return response(url.includes('/auth/me/')?accounts[0]:{email_enabled:true,deadline_reminders:true,due_soon_days:3,language:'en'});}));
 const user=userEvent.setup();show(<Account/>);await user.type(screen.getByLabelText('Current password'),'Original-secret-123');await user.type(screen.getByLabelText('New password'),'Changed-secret-123');await user.type(screen.getByLabelText('Confirm new password'),'mismatch');await user.click(screen.getByRole('button',{name:'Change password'}));expect(await screen.findByRole('alert')).toHaveTextContent('The passwords do not match.');expect(writes).toHaveLength(0);await user.clear(screen.getByLabelText('Confirm new password'));await user.type(screen.getByLabelText('Confirm new password'),'Changed-secret-123');await user.click(screen.getByRole('button',{name:'Change password'}));await waitFor(()=>expect(writes[0]).toEqual({url:'/api/v1/auth/password/change/',data:{current_password:'Original-secret-123',new_password:'Changed-secret-123',confirm_password:'Changed-secret-123'}}));expect(await screen.findByText('Password changed. Your other sessions have been signed out.')).toBeInTheDocument();expect(screen.getByLabelText('New password')).toHaveValue('');
});
it('retains reset credentials through StrictMode initialization and removes them from the location',async()=>{
 window.history.replaceState(null,'','/reset-password#uid=synthetic-id&token=synthetic-token');let saved:unknown;
 vi.stubGlobal('fetch',vi.fn(async(url:string,init?:RequestInit)=>{if(url.includes('/csrf/'))return response({csrfToken:'test'});saved=JSON.parse(String(init?.body));expect(url).not.toContain('synthetic-token');return response(null,204);}));
 const user=userEvent.setup();render(<StrictMode><PasswordRecovery confirm/></StrictMode>);expect(window.location.hash).toBe('');await user.type(screen.getByLabelText('New password'),'Changed-secret-123');await user.type(screen.getByLabelText('Confirm new password'),'Changed-secret-123');await user.click(screen.getByRole('button',{name:'Reset password'}));await waitFor(()=>expect(saved).toMatchObject({uid:'synthetic-id',token:'synthetic-token'}));expect(await screen.findByText('Password reset complete. Sign in with your new password.')).toBeInTheDocument();
});
it('renders Arabic notification controls while preserving authored titles and marks the exact notice read',async()=>{
 await i18n.changeLanguage('ar');let path='';
 vi.stubGlobal('fetch',vi.fn(async(url:string,init?:RequestInit)=>{if(url.includes('/csrf/'))return response({csrfToken:'test'});if(init?.method==='POST'){path=url;return response({});}return response({unread_count:1,results:[{id:'n1',kind:'assignment',message:'Academic work was assigned or updated: {{title}}.',params:{title:'Original English record'},created_at:'2026-10-24T09:00:00Z',read_at:null,action_url:'/records/courses?workspace=w1'}]});}));
 const user=userEvent.setup();show(<Notifications/>);expect(await screen.findByText('أُسند أو حُدّث عمل أكاديمي: Original English record.')).toBeInTheDocument();expect(screen.getByRole('link',{name:'فتح'})).toHaveAttribute('href','/records/courses?workspace=w1');await user.click(screen.getByRole('button',{name:'تحديد كمقروء'}));await waitFor(()=>expect(path).toBe('/api/v1/notifications/n1/read/'));
});
