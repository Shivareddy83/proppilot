import { FormEvent, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { login as loginApi, register as registerApi, me } from '../services/api/auth';
import { safeGet, safeRemove, safeSet } from '../services/storage';

const TOKEN_KEY = 'proppilot_access_token';

export type User = { id: number; email: string };

export type AuthResponse = { access_token: string; token_type: 'bearer'; user: User; dev_otp?: string };

export function Login() {
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [tenantSlug, setTenantSlug] = useState('deccan-estates');
  const [devOtp, setDevOtp] = useState('');

  async function submit(e: FormEvent) {
    e.preventDefault(); setError(''); setLoading(true);
    try {
      const result = await loginApi(email, password, tenantSlug);
      safeSet(TOKEN_KEY, result.access_token);
      // Show dev OTP if returned (dev mode / email not configured)
      if (result.dev_otp) {
        setDevOtp(result.dev_otp);
      }
      navigate('/dashboard');
    } catch (err) { setError(err instanceof Error ? err.message : 'Unable to sign in'); }
    finally { setLoading(false); }
  }

  return <AuthShell title="Welcome back" subtitle="Sign in to your PropMental workspace.">
    <form className="space-y-4 mt-7" onSubmit={submit}>
      <input className="input" value={email} onChange={e=>setEmail(e.target.value)} placeholder="Work email" type="email" autoComplete="email" required/>
      <input className="input" value={password} onChange={e=>setPassword(e.target.value)} placeholder="Password" type="password" autoComplete="current-password" minLength={8} required/>
      <div className="text-sm text-white/55 mt-2">
        Tenant slug:
        <input
          className="input input-sm"
          value={tenantSlug}
          onChange={e=>setTenantSlug(e.target.value)}
          placeholder="deccan-estates"
          type="text"
        />
      </div>
      {error && <ErrorMessage>{error}</ErrorMessage>}
      {devOtp && <div className="text-sm text-green-500 rounded-xl border border-green-500/20 bg-green-500/5 px-4 py-3 mt-2">
        <span className="font-medium">Demo OTP auto-filled:</span> <span className="ml-2 text-mono font-bold text-lg">{devOtp}</span>
        <span className="text-xs ml-2 opacity-60">(6-digit code, expires in 10 min, shown for demo purposes)</span>
      </div>}
      <button className="btn btn-primary w-full justify-center" disabled={loading}>{loading ? 'Signing in…' : 'Sign in'}</button>
    </form>
    <AuthFooter text="Don't have an account?" link="/signup" linkText="Sign up"/>
  </AuthShell>;
}

export function Signup() {
  const navigate = useNavigate();
  const [step, setStep] = useState<'tenant'|'password'>('tenant');
  const [tenantName, setTenantName] = useState('');
  const [tenantSlug, setTenantSlug] = useState('');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault(); setError(''); setLoading(true);
    try {
      // Validate password length before calling API
      if (password.length < 12) {
        setError('Password must be at least 12 characters');
        setLoading(false);
        return;
      }
      const result = await registerApi(tenantName, tenantSlug, fullName, email, password);
      safeSet(TOKEN_KEY, result.access_token);
      navigate('/dashboard');
    } catch (err) { setError(err instanceof Error ? err.message : 'Unable to create account'); }
    finally { setLoading(false); }
  }

  const titles: Record<string, string> = { tenant: 'Create your workspace' };
  const subtitles: Record<string, string> = { tenant: 'Enter your builder name, workspace slug, and account details.' };

  return <AuthShell title={titles[step]} subtitle={subtitles[step]}>
    <form className="space-y-4 mt-7" onSubmit={submit}>
      {step === 'tenant' && <>
        <input className="input" value={tenantName} onChange={e=>setTenantName(e.target.value)} placeholder="Builder company name" type="text" required/>
        <input className="input" value={tenantSlug} onChange={e=>setTenantSlug(e.target.value)} placeholder="workspace-slug" type="text" required/>
        <input className="input" value={fullName} onChange={e=>setFullName(e.target.value)} placeholder="Full name" type="text" required/>
        <input className="input" value={email} onChange={e=>setEmail(e.target.value)} placeholder="Work email" type="email" autoComplete="email" required/>
        <input className="input" value={password} onChange={e=>setPassword(e.target.value)} placeholder="Password (12+ characters)" type="password" autoComplete="new-password" minLength={12} required/>
      </>}
      {step !== 'tenant' && <div className="text-sm text-white/55 rounded-xl border border-white/10 bg-white/[.025] px-4 py-3">{email}</div>}
      {error && <ErrorMessage>{error}</ErrorMessage>}
      <button className="btn btn-primary w-full justify-center" disabled={loading}>{loading ? 'Working…' : 'Create account'}</button>
    </form>
    <button className="text-sm text-white/45 hover:text-white mt-4" onClick={()=>{setStep('tenant'); setError('');}}>← Back to tenant setup</button>
    <AuthFooter text="Already have an account?" link="/login" linkText="Sign in"/>
  </AuthShell>;
}

export function SignOut() { safeRemove(TOKEN_KEY); return null; }

function AuthShell({title,subtitle,children}:{title:string;subtitle:string;children:React.ReactNode}) { return <section className="pt-40 pb-24"><div className="container max-w-md"><div className="card p-8"><div className="eyebrow">PropMental AI</div><h1 className="text-3xl font-semibold mt-4">{title}</h1><p className="text-sm text-white/45 mt-2">{subtitle}</p>{children}</div></div></section>; }
function AuthFooter({text,link,linkText}:{text:string;link:string;linkText:string}) { return <p className="text-sm text-white/45 mt-6 text-center">{text} <Link className="text-[var(--accent)]" to={link}>{linkText}</Link></p>; }
function ErrorMessage({children}:{children:React.ReactNode}) { return <div role="alert" className="text-sm text-red-500 rounded-xl border border-red-500/20 bg-red-500/5 px-4 py-3">{children}</div>; }