import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import Login from '../features/identity/Login';
import '../i18n';
afterEach(()=>{cleanup();vi.unstubAllGlobals();});
describe('Sign-in flow',()=>{
  it('requires credentials before starting a session',async()=>{const fetchMock=vi.fn();vi.stubGlobal('fetch',fetchMock);const user=userEvent.setup();render(<Login onSuccess={vi.fn()}/>);await user.click(screen.getByRole('button',{name:'Sign in'}));expect(await screen.findByText('Enter your username.')).toBeInTheDocument();expect(fetchMock).not.toHaveBeenCalled();});
  it('displays a rejected login without reporting success',async()=>{const done=vi.fn();vi.stubGlobal('fetch',vi.fn(async(url:string)=>url.includes('/csrf/')?new Response(JSON.stringify({csrfToken:'csrf'})):new Response(JSON.stringify({detail:'Invalid credentials'}),{status:403})));const user=userEvent.setup();render(<Login onSuccess={done}/>);await user.type(screen.getByLabelText('Username'),'reviewer');await user.type(screen.getByLabelText('Password'),'incorrect');await user.click(screen.getByRole('button',{name:'Sign in'}));expect(await screen.findByRole('alert')).toHaveTextContent('Invalid credentials');expect(done).not.toHaveBeenCalled();});
});
