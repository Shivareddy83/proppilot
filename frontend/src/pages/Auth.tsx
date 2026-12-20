import { FormEvent, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { completeSignup, login as loginApi, requestOtp, verifyOtp } from '../services/api/auth';
import { safeGet, safeRemove, safeSet } from '../services/storage';

const TOKEN_KEY = 'proppilot_access_token';

export function Login() {
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault(); setError(''); setLoading(true);
    try {
      const result = await loginApi(email, password);
      safeSet(TOKEN_KEY, result.access_token);
      navigate('/dashboard');
    } catch (err) { setError(err instanceof Error ? err.message : 'Unable to sign in'); }
    finally { setLoading(false); }
  }

  return <AuthShell title="Welcome back" subtitle="Sign in to your PropPilot workspace.">
    <form className="space-y-4 mt-7" onSubmit={submit}>
      <input className="input" value={email} onChange={e=>setEmail(e.target.value)} placeholder="Work email" type="email" autoComplete="email" required/>
      <input className="input" value={password} onChange={e=>setPassword(e.target.value)} placeholder="Password" type="password" autoComplete="current-password" minLength={8} required/>
      {error && <ErrorMessage>{error}</ErrorMessage>}
      <button className="btn btn-primary w-full justify-center" disabled={loading}>{loading ? 'Signing in…' : 'Sign in'}</button>
    </form>
    <AuthFooter text="Don't have an account?" link="/signup" linkText="Sign up"/>
  </AuthShell>;
}

export function Signup() {
  const navigate = useNavigate();
  const [step, setStep] = useState<'email'|'otp'|'password'>('email');
  const [email, setEmail] = useState('');
  const [otp, setOtp] = useState('');
  const [verificationToken, setVerificationToken] = useState('');
  const [password, setPassword] = useState('');
  const [demoOtp, setDemoOtp] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  async function sendOtp(e: FormEvent) {
    e.preventDefault(); setError(''); setLoading(true);
    try {
      const result = await requestOtp(email);
      setDemoOtp(result.demo_otp ?? ''); setStep('otp');
    } catch (err) { setError(err instanceof Error ? err.message : 'Unable to send verification code'); }
    finally { setLoading(false); }
  }

  async function verify(e: FormEvent) {
    e.preventDefault(); setError(''); setLoading(true);
    try {
      const result = await verifyOtp(email, otp);
      setVerificationToken(result.verification_token); setStep('password');
    } catch (err) { setError(err instanceof Error ? err.message : 'Invalid verification code'); }
    finally { setLoading(false); }
  }

  async function finish(e: FormEvent) {
    e.preventDefault(); setError(''); setLoading(true);
    try {
      const result = await completeSignup(email, verificationToken, password);
      safeSet(TOKEN_KEY, result.access_token); navigate('/dashboard');
    } catch (err) { setError(err instanceof Error ? err.message : 'Unable to create account'); }
    finally { setLoading(false); }
  }

  const titles = { email: 'Create your workspace', otp: 'Verify your email', password: 'Set your password' };
  const subtitles = { email: 'Start with your work email. We’ll verify it before creating your workspace.', otp: `Enter the 6-digit code sent to ${email}.`, password: 'Use at least 8 characters. Your account will be created after this step.' };
  const submit = step === 'email' ? sendOtp : step === 'otp' ? verify : finish;

  return <AuthShell title={titles[step]} subtitle={subtitles[step]}>
    <form className="space-y-4 mt-7" onSubmit={submit}>
      {step === 'email' && <input className="input" value={email} onChange={e=>setEmail(e.target.value)} placeholder="Work email" type="email" autoComplete="email" required/>}
      {step !== 'email' && <div className="text-sm text-white/55 rounded-xl border border-white/10 bg-white/[.025] px-4 py-3">{email}</div>}
      {step === 'otp' && <>
        <input className="input text-center tracking-[.35em]" value={otp} onChange={e=>setOtp(e.target.value.replace(/\D/g,'').slice(0,6))} placeholder="000000" inputMode="numeric" autoComplete="one-time-code" minLength={6} maxLength={6} required/>
        {demoOtp && <div className="rounded-xl border border-[rgba(201,232,107,.25)] bg-[rgba(201,232,107,.06)] px-4 py-3 text-sm text-white/70"><span className="text-[var(--accent)] font-semibold">Development OTP:</span> {demoOtp}<div className="text-xs text-white/35 mt-1">Shown only when explicit development OTP mode is enabled.</div></div>}
      </>}
      {step === 'password' && <input className="input" value={password} onChange={e=>setPassword(e.target.value)} placeholder="Password (8+ characters)" type="password" autoComplete="new-password" minLength={8} required/>}
      {error && <ErrorMessage>{error}</ErrorMessage>}
      <button className="btn btn-primary w-full justify-center" disabled={loading}>{loading ? 'Working…' : step === 'email' ? 'Send verification code' : step === 'otp' ? 'Verify email' : 'Create account'}</button>
    </form>
    {step !== 'email' && <button className="text-sm text-white/45 hover:text-white mt-4" onClick={()=>{setError('');setStep(step === 'password' ? 'otp' : 'email')}}>← Back</button>}
    <AuthFooter text="Already have an account?" link="/login" linkText="Sign in"/>
  </AuthShell>;
}

export function SignOut() { safeRemove(TOKEN_KEY); return null; }

function AuthShell({title,subtitle,children}:{title:string;subtitle:string;children:React.ReactNode}) { return <section className="pt-40 pb-24"><div className="container max-w-md"><div className="card p-8"><div className="eyebrow">PropPilot AI</div><h1 className="text-3xl font-semibold mt-4">{title}</h1><p className="text-sm text-white/45 mt-2">{subtitle}</p>{children}</div></div></section>; }
function AuthFooter({text,link,linkText}:{text:string;link:string;linkText:string}) { return <p className="text-sm text-white/45 mt-6 text-center">{text} <Link className="text-[var(--accent)]" to={link}>{linkText}</Link></p>; }
function ErrorMessage({children}:{children:React.ReactNode}) { return <div role="alert" className="text-sm text-red-300 rounded-xl border border-red-400/20 bg-red-400/5 px-4 py-3">{children}</div>; }
