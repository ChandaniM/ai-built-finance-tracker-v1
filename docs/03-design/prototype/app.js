/* Finance Tracker clickable prototype. All data is made up. No network calls except Google Fonts. */
'use strict';
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>[...r.querySelectorAll(s)];
const N=n=>Math.abs(Math.round(n)).toLocaleString('en-IN');
const R=n=>'₹'+N(n);
const N2=n=>Math.abs(n).toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2});
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const MN=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov'];
const MFULL=['January','February','March','April','May','June','July','August','September','October','November'];
const LAST=10;

/* ---------- sample data ---------- */
const DATA={
 5:{earn:85000,spend:58200,cats:[24000,11900,5200,6100,6800]},
 6:{earn:85000,spend:61450,cats:[24000,12650,5750,6400,8900]},
 7:{earn:91500,spend:54800,cats:[24000,11200,4900,6100,5600]},
 8:{earn:85000,spend:66120,cats:[24000,13100,5300,6350,12400]},
 9:{earn:85000,spend:91250,cats:[24000,15600,6100,7100,24300]},
 10:{earn:85000,spend:57960,cats:[24000,12840,5480,6200,7420],weeks:[11200,15480,13900,17380]}
};
const CATN=['Rent','Food & dining','Transport','Bills & utilities','Shopping','Other'];
const INVM={5:[15000,3210],6:[15000,1840],7:[15000,-2260],8:[15000,-4120],9:[15000,6480],10:[15000,3790]};
const HOLD=[
 {t:'sip',n:'Meridian Flexi Cap Fund - Direct',q:1284.512,inv:120000,val:146820},
 {t:'sip',n:'Northstar Nifty 50 Index Fund',q:3210.884,inv:90000,val:98430},
 {t:'sip',n:'Kaveri Small Cap Fund - Direct',q:905.221,inv:60000,val:54610},
 {t:'sip',n:'Lakshya ELSS Tax Saver',q:612.34,inv:75000,val:83240},
 {t:'stk',n:'TCS',q:12,bp:3520,cp:3310},{t:'stk',n:'INFY',q:40,bp:1410,cp:1562.4},
 {t:'stk',n:'HDFCBANK',q:55,bp:1520,cp:1688.75},{t:'stk',n:'ITC',q:150,bp:402.5,cp:438.2},
 {t:'stk',n:'RELIANCE',q:18,bp:2410,cp:2512.9}
].map(h=>h.t==='stk'?{...h,inv:h.q*h.bp,val:h.q*h.cp}:h);
const seedExp=()=>[
 {id:1,date:'2026-11-27',amount:640,cat:'Food & dining',note:'Dinner with college friends'},
 {id:2,date:'2026-11-24',amount:250,cat:'Transport',note:'Auto to station'},
 {id:3,date:'2026-11-19',amount:1899,cat:'Shopping',note:'Running shoes'},
 {id:4,date:'2026-11-12',amount:480,cat:'Food & dining',note:'Groceries (cash)'},
 {id:5,date:'2026-11-08',amount:2200,cat:'Bills & utilities',note:'Electricity bill'},
 {id:6,date:'2026-11-03',amount:4800,cat:'Bills & utilities',note:'Quarterly society maintenance, parking and water charges for flat B-1204 including the late payment fee from August'}];
const LONGN='Lakshya Dynamic Asset Allocation and Balanced Advantage Fund';
const S={sc:null,sbc:false,user:null,demo:false,consent:false,form:{},errors:{},slip:null,step2Done:false,imports:{},expenses:[],
  mi:LAST,scope:'all',nextId:20,imp:null,editId:null,addOpen:false,seenLoad:false,step1Saved:false,lastRoute:''};

/* ---------- icons ---------- */
const ICO={
 logo:'<svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true"><rect width="28" height="28" rx="8" fill="#fff"/><path d="M7 20V15M12 20V11M17 20V13M22 20V8" stroke="#1F3A5F" stroke-width="3" stroke-linecap="round"/></svg>',
 alert:'<svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="M10 2l8.5 15h-17z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M10 8v4M10 14.2v.1" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
 info:'<svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="8" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M10 9v5M10 6v.1" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
 ok:'<svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="8" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M6.5 10.2l2.4 2.4 4.6-5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
 err:'<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="7" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M8 4.5v4M8 11v.1" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
 up:'<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M6 1.5l5 8.5H1z" fill="currentColor"/></svg>',
 down:'<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M6 10.5L1 2h10z" fill="currentColor"/></svg>',
 file:'<svg width="22" height="22" viewBox="0 0 22 22" aria-hidden="true"><path d="M5 2h8l4 4v14H5z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M13 2v4h4" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>',
 upl:'<svg width="36" height="36" viewBox="0 0 36 36" aria-hidden="true"><path d="M18 24V8M11 14l7-7 7 7" fill="none" stroke="#1F3A5F" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/><path d="M6 24v5h24v-5" fill="none" stroke="#1F3A5F" stroke-width="2.4" stroke-linecap="round"/></svg>',
 chev:'<svg width="10" height="16" viewBox="0 0 10 16" aria-hidden="true"><path d="M8 2L2 8l6 6" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
 chevr:'<svg width="10" height="16" viewBox="0 0 10 16" aria-hidden="true"><path d="M2 2l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
 empty:'<svg width="96" height="72" viewBox="0 0 96 72" aria-hidden="true"><rect x="4" y="30" width="16" height="38" rx="3" fill="#E9EEF4" stroke="#7A8797" stroke-width="2" stroke-dasharray="4 3"/><rect x="28" y="16" width="16" height="52" rx="3" fill="#E9EEF4" stroke="#7A8797" stroke-width="2" stroke-dasharray="4 3"/><rect x="52" y="40" width="16" height="28" rx="3" fill="#E9EEF4" stroke="#7A8797" stroke-width="2" stroke-dasharray="4 3"/><path d="M78 62V8M70 16l8-8 8 8" fill="none" stroke="#1F3A5F" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>',
 dash:'<svg width="22" height="22" viewBox="0 0 22 22" aria-hidden="true"><rect x="3" y="3" width="7" height="9" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.8"/><rect x="12" y="3" width="7" height="5" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.8"/><rect x="12" y="10" width="7" height="9" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.8"/><rect x="3" y="14" width="7" height="5" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>',
 exp:'<svg width="22" height="22" viewBox="0 0 22 22" aria-hidden="true"><path d="M4 5h14M4 11h14M4 17h8" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
 inv:'<svg width="22" height="22" viewBox="0 0 22 22" aria-hidden="true"><path d="M3 17l5-6 4 3 7-9" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
 imp:'<svg width="22" height="22" viewBox="0 0 22 22" aria-hidden="true"><path d="M11 14V3M6.5 7.5L11 3l4.5 4.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><path d="M3.5 13v5h15v-5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
 out:'<svg width="22" height="22" viewBox="0 0 22 22" aria-hidden="true"><path d="M9 4H4v14h5M13 7l4 4-4 4M17 11H8" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
 coll:'<svg width="22" height="22" viewBox="0 0 22 22" aria-hidden="true"><rect x="3" y="3.5" width="16" height="15" rx="2.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M8.5 3.5v15M14.5 8.5l-2.5 2.5 2.5 2.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
 set:'<svg width="22" height="22" viewBox="0 0 22 22" aria-hidden="true"><circle cx="11" cy="8" r="3.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M4 19c0-4 3-6 7-6s7 2 7 6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>'
};
const GL=(v,txt,w=true)=>{const g=v>=0;return `<span class="gl ${g?'gain':'loss'}">${g?ICO.up:ICO.down}${w?`<span class="gw">${g?'Gain':'Loss'}</span> `:''}${txt}</span>`};
const signed=v=>(v>=0?'+':'−')+R(v);
const pct=v=>(v>=0?'+':'−')+Math.abs(v).toFixed(2)+'%';

/* ---------- helpers ---------- */
function greeting(){const h=new Date().getHours();return h<5?'Good night':h<12?'Good morning':h<17?'Good afternoon':h<21?'Good evening':'Good night'}
function monthLabel(i){return MN[i]+' 2026'}
function mdata(i){let d=DATA[i];if(!d)return null;if(S.sc==='stress')d=sdata(i);const known=d.cats.reduce((a,b)=>a+b,0);const cats=[...d.cats,d.spend-known];
  const weeks=d.weeks||(()=>{const p=[.19,.27,.24];const w=p.map(x=>Math.round(d.spend*x));w.push(d.spend-w.reduce((a,b)=>a+b,0));return w})();
  return {...d,cats,weeks,saved:d.earn-d.spend}}
function totals(list){const inv=list.reduce((a,h)=>a+h.inv,0),val=list.reduce((a,h)=>a+h.val,0);return{inv,val,pl:val-inv,pc:(val-inv)/inv*100}}
const SF=4566;
function sdata(i){const d=DATA[i];const k=x=>Math.round(x*SF);const o={earn:k(d.earn),spend:k(d.spend),cats:d.cats.map(k)};if(d.weeks)o.weeks=d.weeks.map(k);if(i===10){o.earn=388000000;o.spend=264543211}return o}
let _hs=null;function hold(){if(S.sc==='loss')return HOLD.map(h=>({...h,val:Math.round(h.val*.88)}));
 if(S.sc==='stress'){if(!_hs){const T=123456789,f=T/HOLD.reduce((a,h)=>a+h.inv,0);_hs=HOLD.map((h,i)=>({...h,n:i===2?LONGN:h.n,inv:Math.round(h.inv*f),val:Math.round(h.val*f*.8176)}));_hs[_hs.length-1].inv+=T-_hs.reduce((a,h)=>a+h.inv,0)}return _hs}return HOLD}
const lc=t=>{const n=String(t).length;return n>=13?'l2':n>=11?'l1':''};
const vv=(t,x='')=>'<span class="v '+lc(t.replace(/<[^>]*>/g,''))+' '+x+'">'+t+'</span>';
const numv=v=>{const c=String(v);return c.replace(/[^0-9,₹−-]/g,'')};
function hasData(){return S.demo||Object.keys(S.imports).length>0}
function say(t){$('#live').textContent='';setTimeout(()=>$('#live').textContent=t,50)}
function toast(msg,undo){const h=$('#toast-host');h.innerHTML=`<div class="toast" role="status"><span>${esc(msg)}</span>${undo?'<button data-act="undo">Undo</button>':''}</div>`;clearTimeout(toast.t);toast.t=setTimeout(()=>h.innerHTML='',5000)}
function fileCheck(f,exts,maxMB,kind){const ext=(f.name.split('.').pop()||'').toLowerCase();
  if(!exts.includes(ext)){if(ext==='pdf'&&kind==='stmt')return {code:'pdf',msg:'PDF statements are not supported yet. Please upload a CSV or XLSX file. You can start from our template.'};return {code:'type',msg:`.${ext} files can't be uploaded. Use ${exts.map(e=>e.toUpperCase()).join(', ')}.`}}
  if(f.size>maxMB*1048576)return {code:'size',msg:`This file is ${(f.size/1048576).toFixed(0)} MB. The limit is ${maxMB} MB. Nothing was uploaded.`};return null}
function download(name,text){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type:'text/csv'}));a.download=name;a.click()}
const TEMPLATES={bank:'Date,Description,Debit,Credit\n01/11/2026,Salary credit,,85000\n02/11/2026,Rent,24000,\n',sip:'Fund name,Units,Invested amount,Current value\nExample Fund,100.000,10000,11500\n',stock:'Symbol,Quantity,Buy price,Current price\nEXAMPLE,10,100.00,112.50\n'};
const TYPES={bank:{t:'Bank statement',d:'Transactions in and out of your account',unit:'transactions'},sip:{t:'SIP / mutual fund statement',d:'Fund name, units, invested amount, current value',unit:'funds'},stock:{t:'Stock holdings',d:'Symbol, quantity, buy price, current price',unit:'holdings'}};

/* ---------- shell ---------- */
const NAV=[['dashboard','Dashboard',ICO.dash],['expenses','Expenses',ICO.exp],['investments','Investments',ICO.inv],['import','Imports',ICO.imp,'#/import/bank'],['settings','Account',ICO.set]];
function shell(route,body,cls=''){
 const items=NAV.map(([r,l,i,h])=>`<li><a href="${h||'#/'+r}" title="${l}" ${route===r?'aria-current="page"':''}>${i}<span class="lbl">${l}</span></a></li>`).join('');
 const tabs=NAV.map(([r,l,i,h])=>`<a href="${h||'#/'+r}" ${route===r?'aria-current="page"':''}>${i}<span>${l}</span></a>`).join('');
 const em=esc(S.user?.email||'');
 return `<div class="app${S.sbc?' collapsed':''}" id="appshell"><aside class="side on-dark"><a class="brand" href="#/dashboard" title="Finance Tracker">${ICO.logo}<span class="lbl">Finance Tracker</span></a><nav aria-label="Main"><ul>${items}</ul></nav><div class="side-foot"><p class="who-em lbl" title="${em}">${em}</p><ul><li><a href="#/login" data-act="signout" title="Sign out">${ICO.out}<span class="lbl">Sign out</span></a></li><li class="coll-li"><button type="button" data-act="coll" aria-expanded="${!S.sbc}" aria-controls="appshell" title="${S.sbc?'Expand':'Collapse'} sidebar">${ICO.coll}<span class="lbl">${S.sbc?'Expand sidebar':'Collapse sidebar'}</span></button></li></ul></div></aside><div class="content"><header class="nav m-only"><div class="nav-in"><a class="brand" href="#/dashboard">${ICO.logo}Finance Tracker</a><div class="who"><a href="#/login" data-act="signout" class="so-m">Sign out</a></div></div></header><main id="main" tabindex="-1" class="${cls}">${body}</main></div></div><nav class="tabbar" aria-label="Main">${tabs}</nav>`}
function flatShell(body,cls='narrow'){return `<header class="nav"><div class="nav-in"><a class="brand" href="#/login">${ICO.logo}Finance Tracker</a><div class="who" style="margin-left:auto"><span class="saved" style="color:var(--c-on-brand-muted)">${S.user?esc(S.user.email):''}</span></div></div></header><main id="main" tabindex="-1" class="${cls}">${body}</main>`}
function field(id,label,{type='text',hint='',value='',extra='',prefix='',inputmode='',cls=''}={}){
 const e=S.errors[id];const v=esc(value!==''?value:(S.form[id]??''));
 const inp=`<input class="input ${cls}" id="${id}" name="${id}" type="${type}" ${inputmode?`inputmode="${inputmode}"`:''} value="${v}" ${e?`aria-invalid="true"`:''} aria-describedby="${id}-h${e?` ${id}-e`:''}" ${extra}>`;
 return `<div class="field"><label for="${id}">${label}</label>${prefix?`<div class="affix"><span aria-hidden="true">${prefix}</span>${inp}</div>`:inp}${hint?`<div class="hint" id="${id}-h">${hint}</div>`:`<span id="${id}-h"></span>`}${e?`<div class="err" id="${id}-e">${ICO.err}<span>${esc(e)}</span></div>`:''}</div>`}
function errSummary(){const ks=Object.keys(S.errors);if(!ks.length)return '';return `<div class="callout err-c" role="alert" id="errsum" tabindex="-1">${ICO.alert}<div><b>${ks.length} thing${ks.length>1?'s':''} to fix before you continue</b><ul style="margin:6px 0 0;padding-left:18px">${ks.map(k=>`<li><a href="#" data-act="focusf" data-id="${k}">${esc(S.errors[k])}</a></li>`).join('')}</ul></div></div>`}

/* ---------- auth ---------- */
function authFrame(inner){return `<div class="auth"><section class="auth-art on-dark" aria-hidden="false"><a class="brand" href="#/login" style="color:#fff">${ICO.logo}Finance Tracker</a><div><p class="art-h">Know what you keep, and whether your investments are working.</p><ul><li>${ICO.ok}<span>Upload a bank, SIP or stock file once. No account linking.</span></li><li>${ICO.ok}<span>Two honest numbers: net savings and investment gain or loss.</span></li><li>${ICO.ok}<span>Delete everything yourself, any time.</span></li></ul></div><p class="art-num">INR only &middot; made-up sample data in this prototype</p></section><main class="auth-form" id="main" tabindex="-1"><div class="box">${inner}</div></main></div>`}
function pwdField(id,label,hint){const e=S.errors[id];return `<div class="field"><label for="${id}">${label}</label><div class="pwd"><input class="input" id="${id}" name="${id}" type="password" autocomplete="${id==='pw'&&S.mode==='signup'?'new-password':'current-password'}" ${e?'aria-invalid="true"':''} aria-describedby="${id}-h${e?` ${id}-e`:''}" value="${esc(S.form[id]||'')}"><button type="button" class="btn ghost sm" data-act="showpw" data-id="${id}" aria-pressed="false">Show</button></div>${hint?`<div class="hint" id="${id}-h">${hint}</div>`:`<span id="${id}-h"></span>`}${e?`<div class="err" id="${id}-e">${ICO.err}<span>${esc(e)}</span></div>`:''}</div>`}
const V={
 login(){S.mode='login';return authFrame(`<h1>Welcome back</h1><p class="muted">Sign in to see your dashboard.</p><form data-form="login" novalidate style="margin-top:24px">${S.errors.form?`<div class="callout err-c" role="alert" id="errsum" tabindex="-1">${ICO.alert}<div><b>${esc(S.errors.form)}</b></div></div>`:''}${field('email','Email',{type:'email',extra:'autocomplete="email"'})}${pwdField('pw','Password')}<p class="small" style="margin:-8px 0 20px"><a href="#/reset">Forgot your password?</a></p><button class="btn" style="width:100%">Sign in</button></form><p class="switch">New here? <a href="#/signup">Create an account</a></p><p class="small muted" style="margin-top:24px">Prototype: any email and the password <span class="num">demo-pass-1</span> opens the sample account. Anything else shows the error state.</p>`)},
 signup(){S.mode='signup';return authFrame(`<h1>Create your account</h1><p class="muted">One person per login. We ask for your details after you read how we use them.</p><form data-form="signup" novalidate style="margin-top:24px">${field('email','Email',{type:'email',extra:'autocomplete="email"'})}${pwdField('pw','Password','At least 10 characters. A phrase of 3 or 4 words works well.')}<button class="btn" style="width:100%">Create account</button></form><p class="switch">Already registered? <a href="#/login">Sign in</a></p>`)},
 reset(){return authFrame(S.resetSent?`<h1>Check your email</h1><div class="callout ok" role="status">${ICO.ok}<div>If an account exists for <b>${esc(S.form.email||'that address')}</b>, a reset link is on its way. It works for 30 minutes.</div></div><a class="btn secondary" href="#/login">Back to sign in</a>`:`<h1>Reset your password</h1><p class="muted">Enter your email and we will send a link.</p><form data-form="reset" novalidate style="margin-top:24px">${field('email','Email',{type:'email'})}<button class="btn" style="width:100%">Send reset link</button></form><p class="switch"><a href="#/login">Back to sign in</a></p>`)},
 expired(){return authFrame(`<h1>You were signed out</h1><div class="callout info" role="status">${ICO.info}<div>For your safety we sign you out after 30 minutes of no activity. Nothing you saved was lost.</div></div><a class="btn" href="#/login" style="width:100%">Sign in again</a>`)},
 goodbye(){return authFrame(`<h1>Your data has been deleted</h1><div class="callout ok" role="status">${ICO.ok}<div><b>Deletion verified at ${new Date().toLocaleTimeString('en-IN',{hour:'2-digit',minute:'2-digit'})}</b>Records found: <span class="num">0</span>. Files found: <span class="num">0</span>. Your login no longer works.<br><br>Copies in encrypted backups are removed within 14 days, as the privacy notice says.</div></div><a class="btn secondary" href="#/signup">Start fresh</a>`)},

 /* consent */
 consent(){return flatShell(`<div class="page-head"><div><p class="micro">Before you enter anything</p><h1>How we handle your data</h1></div></div><div class="card"><ul class="list"><li><div class="grow"><h3>What we store</h3><p class="muted small">Name, age, salary, CTC, your salary slip, and the transactions and holdings you confirm. Nothing else.</p></div></li><li><div class="grow"><h3>Statement files are deleted after import</h3><p class="muted small">We keep only the records you confirm. Your salary slip stays until you delete it.</p></div></li><li><div class="grow"><h3>No sharing, no analytics</h3><p class="muted small">No third parties. Nobody at the company can open your data by default; any admin access is logged.</p></div></li><li><div class="grow"><h3>You can delete everything</h3><p class="muted small">From Account, one action removes your files, records and login. Encrypted backups keep a copy for up to 14 days, then it is gone.</p></div></li></ul><details style="margin-top:8px"><summary style="cursor:pointer;font-weight:700;min-height:44px;display:flex;align-items:center">Read the full privacy notice</summary><p class="small muted">Prototype placeholder. The final notice text needs legal review before real users (DPDP Act 2023 applicability not verified).</p></details>
 <form data-form="consent" novalidate style="margin-top:16px">${S.errors.consent?`<div class="callout err-c" role="alert" id="errsum" tabindex="-1">${ICO.alert}<div><b>${esc(S.errors.consent)}</b></div></div>`:''}<div class="check"><input type="checkbox" id="consent" name="consent" ${S.consent?'checked':''} aria-describedby="consent-h"><label for="consent">I have read the privacy notice and agree that Finance Tracker stores the data I enter.</label></div><span id="consent-h"></span>
 <div class="btn-row" style="margin-top:20px"><button class="btn">Agree and continue</button><a class="btn ghost" href="#/declined">No thanks</a></div></form></div>`)},
 declined(){return flatShell(`<div class="empty card"><h1>No problem</h1><p>Without your agreement we can't store anything, so we haven't. You can delete this account now or come back and agree later.</p><div class="btn-row" style="justify-content:center"><a class="btn" href="#/consent">Go back</a><a class="btn secondary" href="#/login">Sign out</a></div></div>`)},

 /* onboarding 1 */
 onb1(){const refused=S.refused;
  if(refused)return flatShell(`<div class="card" role="alert"><p class="micro">Step 1 of 2</p><h1 style="margin:6px 0 12px">You must be 18 or older</h1><p>Finance Tracker is for adults only. <b>Nothing you entered has been saved</b>, and the form has been cleared.</p><div class="btn-row" style="margin-top:20px"><a class="btn" href="#/login" data-act="signout">Sign out</a><a class="btn secondary" href="#/onb/1" data-act="retry18">I entered the wrong age</a></div></div>`);
  const slip=S.slip,ae=S.errors.slip;
  const f=S.form,nm=x=>+String(x||'').replace(/[,\s₹]/g,''),ctcWarn=(nm(f.ctc)>0&&nm(f.salary)>0&&nm(f.ctc)<12*nm(f.salary));
  return flatShell(`${stepper(1)}<div class="page-head"><div><h1>About you</h1><p>Four details and your latest salary slip. This sets your income baseline.</p></div></div>${errSummary()}
 <form class="card" data-form="step1" novalidate>
 ${field('name','Full name',{extra:'autocomplete="name"'})}
 <div class="row2">${field('age','Age',{inputmode:'numeric',hint:'Whole years. You must be 18 or older.',cls:'num'})}<div></div></div>
 <div class="row2">${field('salary','Monthly take-home salary',{prefix:'₹',inputmode:'numeric',hint:'What reaches your bank account each month.',cls:'num'})}${field('ctc','Annual CTC',{prefix:'₹',inputmode:'numeric',hint:'Cost to company, per year, from your offer or slip.',cls:'num'})}</div>
 ${ctcWarn?`<div class="callout warn" role="status" style="margin-top:-8px">${ICO.alert}<div><b>CTC looks low for this salary</b>12 × your monthly salary is ${R(12*nm(f.salary))}, but CTC is ${R(nm(f.ctc))}. You can still continue; please check both numbers.</div></div>`:''}
 <div class="field"><span class="lbl" id="slip-l">Salary slip</span><div class="hint" id="slip-h" style="margin:-2px 0 8px">PDF, JPG or PNG, up to 10 MB. We store it for you; we do not read it. Type the figures above yourself.</div>
 ${slip?`<div class="chip">${ICO.file}<span class="nm">${esc(slip.name)}</span><span class="small muted num">${(slip.size/1048576).toFixed(1)} MB</span><button type="button" class="btn ghost sm" data-act="rmslip">Remove</button></div>`:dropzone('slip',['pdf','jpg','png'],'Drop your salary slip here',false)}
 ${ae?`<div class="err" id="slip-e" role="alert">${ICO.err}<span>${esc(ae)}</span></div>`:''}</div>
 <div class="btn-row" style="margin-top:8px"><button class="btn">Save and continue</button><span class="saved">Progress is saved each step</span></div></form>
 <p class="proto" style="justify-content:flex-start;margin-top:16px"><span class="lab">Prototype</span><button data-act="fill1">Fill valid sample</button><button data-act="fill17">Fill age 17</button></p>`)}
};
function stepper(n){const li=(i,l)=>`<li class="${i<n?'done':''}" ${i===n?'aria-current="step"':''}><span class="dot">${i<n?'✓':i}</span>${l}<span class="sr">${i<n?' (done)':i===n?' (current step)':''}</span></li>`;return `<ol class="stepper" aria-label="Setup progress">${li(1,'Your details')}${li(2,'Add your data')}</ol>`}
function dropzone(id,exts,title,multi,samples){
 return `<div class="drop" data-drop="${id}"><div aria-hidden="true">${ICO.upl}</div><p style="font-weight:700">${title}</p><p class="small muted">or choose a file &middot; ${exts.map(e=>e.toUpperCase()).join(', ')} &middot; max 10 MB</p><label class="btn secondary" style="margin-top:8px;cursor:pointer" for="file-${id}">Choose file</label><input class="sr" type="file" id="file-${id}" data-file="${id}" accept="${exts.map(e=>'.'+e).join(',')}" tabindex="0">${samples||(id==='slip'?`<div class="proto"><span class="lab">Prototype try</span><button type="button" data-act="slip" data-v="ok">2 MB PDF</button><button type="button" data-act="slip" data-v="exe">.exe file</button><button type="button" data-act="slip" data-v="big">25 MB file</button></div>`:'')}</div>`}

/* ---------- onboarding 2 ---------- */
V.onb2=function(){
 const st=t=>S.imports[t]?`<span class="pill gain">${ICO.ok.replace('width="20" height="20"','width="14" height="14"')}Added: ${S.imports[t].count} ${TYPES[t].unit}</span>`:`<span class="pill neutral">Not added</span>`;
 const rows=Object.keys(TYPES).map(t=>`<li><div class="grow"><h3>${TYPES[t].t}</h3><p class="small muted">${TYPES[t].d}</p></div>${st(t)}<a class="btn secondary sm" href="#/import/${t}">${S.imports[t]?'Replace':'Upload'}<span class="sr"> ${TYPES[t].t}</span></a></li>`).join('');
 const mine=S.expenses.slice(0,3);
 return flatShell(`${stepper(2)}<div class="page-head"><div><h1>Add your data</h1><p>Everything here is optional. Skip now and finish later; your progress is saved.</p></div><span class="saved">${ICO.ok.replace('width="20" height="20"','width="16" height="16"')} Step 1 saved</span></div>
 <section class="card" aria-labelledby="up-h"><h2 id="up-h">Upload files</h2><p class="muted small">CSV or XLSX. We read the file, you check it, and only then it is saved. Then the file is deleted.</p><ul class="list">${rows}</ul><p class="small muted">Need a starting point? Download a template: ${Object.keys(TYPES).map(t=>`<a href="#" data-act="tpl" data-t="${t}">${t==='bank'?'bank':t==='sip'?'SIP':'stocks'} template</a>`).join(' &middot; ')}</p></section>
 <section class="card" style="margin-top:16px" aria-labelledby="ex-h"><h2 id="ex-h">Add a cash expense</h2><p class="muted small" style="margin-bottom:16px">For spending that is not in a bank file.</p>${expenseForm('onb')}${mine.length?`<ul class="list" style="margin-top:12px">${mine.map(e=>`<li><span class="num">${fdate(e.date)}</span><span class="grow">${esc(e.note||e.cat)}</span><span class="num">${R(e.amount)}</span></li>`).join('')}</ul>`:''}</section>
 <div class="btn-row" style="margin-top:24px;justify-content:space-between"><a class="btn ghost" href="#/dashboard" data-act="skip2">Skip for now</a><a class="btn" href="#/dashboard" data-act="finish2">Go to dashboard</a></div>`)};
function fdate(d){const[y,m,dd]=d.split('-');return `${dd}/${m}/${y}`}
function expenseForm(ctx,e){const id=e?.id||'';const er=S.errors;
 const fld=(n,l,html,h)=>`<div class="field" style="margin-bottom:12px"><label for="x-${n}">${l}</label>${html}${er['x-'+n]?`<div class="err" id="x-${n}-e">${ICO.err}<span>${esc(er['x-'+n])}</span></div>`:''}</div>`;
 const bad=n=>er['x-'+n]?'aria-invalid="true" aria-describedby="x-'+n+'-e"':'';
 return `<form data-form="expense" data-ctx="${ctx}" data-id="${id}" novalidate><div class="row2">${fld('date','Date',`<input class="input num" id="x-date" name="date" placeholder="dd/mm/yyyy" value="${esc(S.form['x-date']??(e?fdate(e.date):'27/11/2026'))}" ${bad('date')}>`)}${fld('amount','Amount',`<div class="affix"><span aria-hidden="true">₹</span><input class="input num" id="x-amount" name="amount" inputmode="decimal" value="${esc(S.form['x-amount']??(e?e.amount:''))}" ${bad('amount')}></div>`)}</div><div class="row2">${fld('cat','Category',`<select class="input" id="x-cat" name="cat">${CATN.map(c=>`<option ${((S.form['x-cat']||e?.cat)===c)?'selected':''}>${c}</option>`).join('')}</select>`)}${fld('note','Note (optional)',`<input class="input" id="x-note" name="note" maxlength="80" value="${esc(S.form['x-note']??(e?.note||''))}">`)}</div><div class="btn-row"><button class="btn sm">${e?'Save changes':'Add expense'}</button>${e?'<button type="button" class="btn ghost sm" data-act="canceledit">Cancel</button>':''}</div></form>`}

/* ---------- import ---------- */
const FIELDS={bank:[['date','Date',1],['desc','Description',1],['debit','Money out (debit)',1],['credit','Money in (credit)',1]],sip:[['fund','Fund name',1],['units','Units',1],['inv','Invested amount',1],['val','Current value',1]],stock:[['sym','Symbol',1],['qty','Quantity',1],['bp','Buy price',1],['cp','Current price',1]]};
const HEAD={bank:[['Txn Date','date'],['Narration','desc'],['Withdrawal Amt.','debit'],['Cr Amount',''],['Closing Balance','-'],['Ref No.','-']],sip:[['Scheme','fund'],['Units Held','units'],['Cost Value','inv'],['Mkt Val','']],stock:[['Scrip','sym'],['Qty','qty'],['Avg Cost','bp'],['LTP','']]};
const SAMPLE={bank:[['27/11/2026','UPI/Swiggy/order 4821','640.00',''],['26/11/2026','NEFT/Meridian AMC SIP','15000.00',''],['25/11/2026','UPI/Metro card recharge','500.00',''],['01/11/2026','SALARY NOV 2026','','85000.00'],['02/11/2026','RENT/Landlord','24000.00','']],
 sip:HOLD.filter(h=>h.t==='sip').map(h=>[h.n,h.q.toFixed(3),N(h.inv),N(h.val)]),stock:HOLD.filter(h=>h.t==='stk').map(h=>[h.n,h.q,N2(h.bp),N2(h.cp)])};
V.import=function(type){
 const T=TYPES[type];if(!T)return V.onb2();
 if(!S.imp||S.imp.type!==type)S.imp={type,stage:'upload',file:null,sc:'good',map:Object.fromEntries(HEAD[type].map(([h,f])=>[h,f])),onlyBad:false,err:null};
 const I=S.imp;const stages=['Upload','Match columns','Review','Done'];const si={upload:0,map:1,review:2,done:3,fail:1}[I.stage];
 const sp=`<ol class="stepper" aria-label="Import progress">${stages.map((l,i)=>`<li class="${i<si?'done':''}" ${i===si?'aria-current="step"':''}><span class="dot">${i<si?'✓':i+1}</span>${l}</li>`).join('')}</ol>`;
 let body='';
 if(I.stage==='upload'){
  body=`<section class="card"><h2>${T.t}</h2><p class="muted small" style="margin-bottom:16px">${T.d}. CSV or XLSX, up to 10 MB or about 20,000 rows. PDF statements are coming later.</p>${I.err?`<div class="callout err-c" role="alert" id="errsum" tabindex="-1">${ICO.alert}<div><b>${esc(I.err.title||"This file can't be used")}</b>${esc(I.err.msg)}<div class="btn-row"><a class="btn secondary sm" href="#" data-act="tpl" data-t="${type}">Download the ${type} template</a></div></div></div>`:''}${dropzone('imp',['csv','xlsx'],`Drop your ${T.t.toLowerCase()} here`,false,`<div class="proto"><span class="lab">Prototype try</span><button type="button" data-act="imp" data-v="good">Good file</button><button type="button" data-act="imp" data-v="dupe">Same file again</button><button type="button" data-act="imp" data-v="pdf">PDF</button><button type="button" data-act="imp" data-v="big">14 MB</button><button type="button" data-act="imp" data-v="rows">31,400 rows</button><button type="button" data-act="imp" data-v="bad">Unreadable</button></div>`)}<p class="small muted" style="margin-top:16px">No file? <a href="#/expenses">Enter ${type==='bank'?'expenses':'data'} by hand</a> instead.</p></section>`}
 if(I.stage==='map'){
  const need=FIELDS[type].filter(f=>f[2]&&!Object.values(I.map).includes(f[0]));
  const opt=(h)=>`<select class="input" style="min-height:40px;padding:0 32px 0 10px" data-map="${esc(h)}" aria-label="Field for column ${esc(h)}"><option value="">Choose a field</option>${FIELDS[type].map(([k,l])=>`<option value="${k}" ${I.map[h]===k?'selected':''}>${l}</option>`).join('')}<option value="-" ${I.map[h]==='-'?'selected':''}>Ignore this column</option></select>`;
  body=`<section class="card"><h2>Match your columns</h2><p class="muted small">We matched what we could from <b>${esc(I.file.name)}</b>. Check each row and fix the ones marked.</p><div class="scroll" style="margin-top:12px"><table class="tbl stack-m"><thead><tr><th scope="col">Column in your file</th><th scope="col">Example</th><th scope="col">Matches field</th><th scope="col">Status</th></tr></thead><tbody>${HEAD[type].map(([h],i)=>{const ok=I.map[h];return `<tr><td class="nm">${esc(h)}</td><td class="num muted">${esc(SAMPLE[type][0][i]??'')}</td><td>${opt(h)}</td><td>${ok?`<span class="pill gain">${ICO.ok.replace('width="20" height="20"','width="14" height="14"')}${ok==='-'?'Ignored':'Matched'}</span>`:`<span class="pill warn">${ICO.alert.replace('width="20" height="20"','width="14" height="14"')}Needs a match</span>`}</td></tr>`}).join('')}</tbody></table></div>
  ${need.length?`<div class="callout warn" role="status">${ICO.alert}<div><b>Still needed: ${need.map(f=>f[1]).join(', ')}</b>Pick the column from your file that holds it, then continue.</div></div>`:`<div class="callout ok" role="status">${ICO.ok}<div>All required fields are matched.</div></div>`}
  <div class="btn-row"><button class="btn" data-act="tomap-review" ${need.length?'aria-disabled="true"':''}>Continue to review</button><button class="btn ghost" data-act="cancelimp">Cancel</button></div></section>`}
 if(I.stage==='fail'){
  body=`<section class="card"><div class="callout err-c" role="alert" id="errsum" tabindex="-1">${ICO.alert}<div><b>We couldn't read this file</b>Nothing was saved. Here is what went wrong.</div></div><ul class="list"><li>${ICO.err}<div class="grow"><b>Row 1:</b> no header row found. The first row looks like a title ("Account statement").</div></li><li>${ICO.err}<div class="grow"><b>Columns D and E:</b> contain text such as "Dr/Cr" where an amount was expected (212 rows).</div></li><li>${ICO.err}<div class="grow"><b>Column A:</b> dates in 3 different formats.</div></li></ul><div class="btn-row" style="margin-top:12px"><a class="btn" href="#/expenses">Enter ${type==='bank'?'expenses':'data'} by hand</a><a class="btn secondary" href="#" data-act="tpl" data-t="${type}">Download the template</a><button class="btn ghost" data-act="again">Try another file</button></div></section>`}
 if(I.stage==='review'){body=reviewBody(type,I)}
 if(I.stage==='done'){const c=I.count;body=`<section class="card" style="text-align:center;padding:40px 24px"><div style="color:var(--c-gain)">${ICO.ok.replace('width="20" height="20"','width="44" height="44"')}</div><h1 style="margin:12px 0 6px">${c} ${T.unit} added</h1><p class="muted">Your file <b>${esc(I.file.name)}</b> has been deleted. Only the records you confirmed are kept.</p><div class="btn-row" style="justify-content:center;margin-top:20px"><a class="btn" href="#/dashboard" data-act="finish2">See your dashboard</a><a class="btn secondary" href="#/onb/2">Add another file</a></div></section>`}
 return shell('import',`<p class="micro" style="margin-bottom:8px">Add your data</p>${sp}${body}`,'wide-form')};
function reviewBody(type,I){
 const dupe=I.sc==='dupe';let th='',rows='',sum;
 if(type==='bank'){th='<th scope="col">Date</th><th scope="col">Description</th><th scope="col" class="r">Amount</th><th scope="col">Category</th><th scope="col">Status</th>';
  const cat=['Food & dining','Other','Transport','Income','Rent'];
  const raw=[['27/11/2026','UPI/Swiggy/order 4821',-640,0],['26/11/2026','NEFT/Meridian AMC SIP',-15000,1],['25/11/2026','UPI/Metro card recharge',-500,2],['01/11/2026','SALARY NOV 2026',85000,3],['02/11/2026','RENT/Landlord',-24000,4],['31/02/2026','ATM/withdrawal',-2000,1,'bad','Date is not valid. Row will be skipped.'],['19/11/2026','UPI/Chai point',-120,0]];
  rows=raw.map((r,i)=>{const st=r[4]==='bad'?'bad':(dupe&&i>3?'dupe':'');if(I.onlyBad&&!st)return '';return `<tr class="${st}"><td class="num">${r[0]}</td><td class="nm">${esc(r[1])}</td><td class="r">${r[2]<0?'−':'+'}${R(r[2])}</td><td><select aria-label="Category for ${esc(r[1])}">${['Food & dining','Rent','Transport','Bills & utilities','Shopping','Income','Investment (not spending)','Other'].map(c=>`<option ${(r[1].includes('SIP')?c.startsWith('Invest'):c===cat[r[3]])?'selected':''}>${c}</option>`).join('')}</select></td><td>${st==='bad'?`<span class="pill loss">${ICO.err.replace('16','13')}${r[5]}</span>`:st==='dupe'?'<span class="pill warn">Already imported</span>':'<span class="pill gain">Ready</span>'}</td></tr>`}).join('');
  sum=dupe?[['Rows read',142],['Ready to import',101],['Already imported (skipped)',38],['Skipped: problems',3]]:[['Rows read',142],['Ready to import',139],['Already imported (skipped)',0],['Skipped: problems',3]];I.count=sum[1][1]}
 else if(type==='sip'){th='<th scope="col">Fund</th><th scope="col" class="r">Units</th><th scope="col" class="r">Invested</th><th scope="col" class="r">Current value</th><th scope="col" class="r">Gain / loss</th>';
  rows=HOLD.filter(h=>h.t==='sip').map(h=>`<tr class="${dupe?'dupe':''}"><td class="nm">${esc(h.n)}</td><td class="r">${h.q.toFixed(3)}</td><td class="r">${R(h.inv)}</td><td class="r">${R(h.val)}</td><td class="r">${GL(h.val-h.inv,signed(h.val-h.inv))}</td></tr>`).join('');
  sum=dupe?[['Rows read',4],['Ready to import',0],['Already imported (skipped)',4],['Skipped: problems',0]]:[['Rows read',4],['Ready to import',4],['Already imported (skipped)',0],['Skipped: problems',0]];I.count=sum[1][1]}
 else{th='<th scope="col">Symbol</th><th scope="col" class="r">Qty</th><th scope="col" class="r">Buy price</th><th scope="col" class="r">Current price</th><th scope="col" class="r">Value</th>';
  rows=HOLD.filter(h=>h.t==='stk').map(h=>`<tr class="${dupe?'dupe':''}"><td class="nm">${h.n}</td><td class="r">${h.q}</td><td class="r">₹${N2(h.bp)}</td><td class="r">₹${N2(h.cp)}</td><td class="r">${R(h.val)}</td></tr>`).join('');
  sum=dupe?[['Rows read',5],['Ready to import',0],['Already imported (skipped)',5],['Skipped: problems',0]]:[['Rows read',5],['Ready to import',5],['Already imported (skipped)',0],['Skipped: problems',0]];I.count=sum[1][1]}
 const nothing=I.count===0;
 return `<section class="card"><h2>Review before saving</h2><p class="muted small">Nothing is saved until you confirm. ${sum[3][1]?`The ${sum[3][1]} problem row${sum[3][1]===1?' is':'s are'} left out; the other ${sum[1][1]} are`:`All ${sum[1][1]} rows are`} saved together or not at all.</p><dl class="kpis kpis4" style="margin:16px 0;gap:12px">${sum.map(([l,v],i)=>`<div class="kpi" style="padding:12px"><dt class="micro" style="font-size:11px">${l}</dt><dd class="v num" style="margin:0;font-size:22px">${v}</dd></div>`).join('')}</dl>
 ${type==='bank'?`<div class="btn-row" style="margin-bottom:8px"><div class="seg" role="group" aria-label="Rows shown"><button aria-pressed="${!I.onlyBad}" data-act="rows" data-v="all">All rows</button><button aria-pressed="${I.onlyBad}" data-act="rows" data-v="bad">Problems only</button></div><span class="small muted">Showing a sample of the first rows</span></div>`:''}
 ${dupe?`<div class="callout warn" role="status">${ICO.alert}<div><b>This looks like a file you already added</b>Matching rows are skipped so your totals are not counted twice.</div></div>`:''}
 <div class="scroll"><table class="tbl stack-m"><caption class="sr">Preview of rows to import</caption><thead><tr>${th}</tr></thead><tbody>${rows||'<tr><td colspan="5" class="muted" style="padding:16px">No problem rows.</td></tr>'}</tbody></table></div>
 <div class="btn-row" style="margin-top:20px"><button class="btn" data-act="confirmimp" ${nothing?'aria-disabled="true"':''}>${nothing?'Nothing new to import':`Import ${I.count} ${TYPES[type].unit}`}</button><button class="btn secondary" data-act="cancelimp">Cancel</button></div><p class="small muted" style="margin-top:12px">After import we delete the file and keep only these records.</p></section>`}

/* ---------- dashboard ---------- */
function monthPicker(){return `<div class="mp" role="group" aria-label="Month"><button data-act="mprev" aria-label="Previous month" ${S.mi===0?'aria-disabled="true"':''}>${ICO.chev}</button><label class="sr" for="mp-sel">Choose month</label><select id="mp-sel" data-act="msel">${MN.map((m,i)=>`<option value="${i}" ${i===S.mi?'selected':''}>${MFULL[i]} 2026</option>`).join('')}</select><button data-act="mnext" aria-label="Next month" ${S.mi===LAST?'aria-disabled="true"':''}>${ICO.chevr}</button></div>`}
function spark(vals,label){const w=120,h=36,max=Math.max(...vals),min=Math.min(...vals)*.8;const pts=vals.map((v,i)=>[4+i*(w-8)/(vals.length-1),h-4-(v-min)/(max-min||1)*(h-10)]);
 return `<svg class="spark" viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(label)}"><polyline points="${pts.map(p=>p.join(',')).join(' ')}" fill="none" stroke="var(--ch-2)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>${pts.map((p,i)=>`<circle cx="${p[0]}" cy="${p[1]}" r="${i===pts.length-1?3.5:0}" fill="var(--ch-1)"/>`).join('')}</svg>`}
function donut(cats,total){const cols=['--ch-1','--ch-2','--ch-3','--ch-4','--ch-5','--ch-6'];let off=0;
 const segs=cats.map((v,i)=>{const p=v/total*100;const s=`<circle r="15.9155" cx="21" cy="21" fill="none" stroke="var(${cols[i]})" stroke-width="7" stroke-dasharray="${Math.max(p-.8,.1)} ${100-Math.max(p-.8,.1)}" stroke-dashoffset="${25-off}"/>`;off+=p;return s}).join('');
 const label='Spending by category: '+cats.map((v,i)=>`${CATN[i]} ${(v/total*100).toFixed(0)} percent`).join(', ');
 return `<div class="donut-wrap"><svg class="donut" viewBox="0 0 42 42" role="img" aria-label="${label}">${segs}<text x="21" y="20" text-anchor="middle" font-size="3" fill="var(--c-muted)" font-family="Manrope" font-weight="700">SPENT</text><text x="21" y="25.2" text-anchor="middle" font-size="${R(total).length>=12?2.7:R(total).length>=10?3.4:4.2}" fill="var(--c-ink)" font-family="IBM Plex Mono" font-weight="600">${R(total)}</text></svg><ul class="legend">${cats.map((v,i)=>`<li><i style="background:var(${cols[i]})"></i><span>${CATN[i]}</span><span class="num">${R(v)}</span><span class="pc">${(v/total*100).toFixed(0)}%</span></li>`).join('')}</ul></div>`}
function trend(){const idx=[5,6,7,8,9,10];const maxE=Math.max(...idx.map(i=>mdata(i).earn));
 return `<ul class="trend">${idx.map(i=>{const d=mdata(i);const over=d.saved<0;const sv=(d.saved<0?'−':'')+R(d.saved);return `<li><button data-act="pickm" data-i="${i}" ${i===S.mi?'aria-current="true"':''} aria-label="${MFULL[i]}: earned ${R(d.earn)}, spent ${R(d.spend)}, ${over?'overspent by':'saved'} ${R(d.saved)}. Select month."><span class="mo">${MN[i]}</span><span class="mid"><span class="track" style="width:${d.earn/maxE*100}%;min-width:40px"><span class="fill${over?' over':''}" style="width:${Math.min(100,d.spend/d.earn*100)}%"></span></span><span class="tx hide-m">Earned <span class="num">${R(d.earn)}</span> &middot; Spent <span class="num">${R(d.spend)}</span></span></span><span class="sv"><span class="${over?'lossw':'muted'}">${over?'▼ overspent':'saved'}</span><b class="${over?'lossw':''}">${sv}</b></span></button></li>`}).join('')}</ul><div class="key" aria-hidden="true"><span><i style="background:var(--ch-track);outline:1.5px solid var(--ch-track-edge)"></i>Earned (full bar)</span><span><i style="background:repeating-linear-gradient(135deg,var(--ch-1) 0 3px,#fff 3px 5px);outline:1.5px solid var(--ch-1);outline-offset:-1.5px"></i>Spent</span><span><i style="background:#fff;border-right:4px solid var(--c-loss);outline:1.5px solid var(--ch-track-edge)"></i>Spent more than earned</span></div>`}
function holdingsTable(list,cap){const t=totals(list);const nm=h=>`<td class="nm" role="cell"><span class="wrap">${esc(h)}</span></td>`;
 const glc=(p,pc)=>`<td class="r glc" role="cell">${GL(p,signed(p))}<span class="pm num">${pct(pc)}</span></td>`;
 return `<div class="scroll"><table class="tbl hold" role="table"><caption class="sr">${cap}</caption><thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader">Holding</th><th scope="col" role="columnheader" class="r hide-m">Invested</th><th scope="col" role="columnheader" class="r">Value</th><th scope="col" role="columnheader" class="r">Gain / loss</th><th scope="col" role="columnheader" class="r hide-m">%</th></tr></thead><tbody role="rowgroup">${list.map(h=>{const p=h.val-h.inv;return `<tr role="row">${nm(h.n)}<td class="r hide-m" role="cell">${R(h.inv)}</td><td class="r val" role="cell">${R(h.val)}</td>${glc(p,p/h.inv*100)}<td class="r hide-m" role="cell">${pct(p/h.inv*100)}</td></tr>`}).join('')}</tbody><tfoot role="rowgroup"><tr role="row"><td role="cell" class="tt">Total</td><td class="r num hide-m" role="cell">${R(t.inv)}</td><td class="r num val" role="cell">${R(t.val)}</td>${glc(t.pl,t.pc)}<td class="r num hide-m" role="cell">${pct(t.pc)}</td></tr></tfoot></table></div>`}
function skeleton(){return `<div aria-busy="true"><span class="sr" role="status">Loading your figures</span><div class="page-head"><div class="sk" style="width:260px;height:32px"></div><div class="sk" style="width:220px;height:46px"></div></div><div class="grid g-dash"><div class="sk span-5" style="height:240px;border-radius:12px"></div><div class="span-7 kpis">${'<div class="sk" style="height:112px;border-radius:12px"></div>'.repeat(4)}</div><div class="sk span-12" style="height:260px;border-radius:12px"></div></div></div>`}
function onboardBanner(){return S.step2Done||S.demo?'':`<div class="callout info" role="status">${ICO.info}<div><b>You skipped step 2 of setup</b>Add a file or an expense to see figures here.<div class="btn-row"><a class="btn sm" href="#/onb/2">Finish setup</a></div></div></div>`}
V.dashboard=function(q){
 const state=q.get('s')||(hasData()?'data':'empty');
 const head=`<div class="page-head"><div><p class="micro">${monthLabel(S.mi).toUpperCase?MFULL[S.mi]+' 2026':''}</p><h1>${greeting()}, ${esc(S.user?.name||'Asha')}</h1><p>Figures come only from the files and entries you added.</p></div>${monthPicker()}</div>`;
 if(state==='loading')return shell('dashboard',skeleton());
 if(state==='error')return shell('dashboard',head+`<div class="card" role="alert"><div class="callout err-c" style="margin:0">${ICO.alert}<div><b>We couldn't load your figures</b>This is on our side. Your data is safe and nothing was changed.<div class="btn-row"><a class="btn sm" href="#/dashboard" data-act="retry">Try again</a><a class="btn secondary sm" href="#/investments">View holdings instead</a></div></div></div></div>`);
 if(state==='empty')return shell('dashboard',`<div class="page-head"><div><h1>${greeting()}, ${esc(S.user?.name||'there')}</h1><p>Your dashboard is empty so far. That is normal on day one.</p></div></div>${onboardBanner()}<div class="card empty">${ICO.empty}<h2>Nothing to show yet</h2><p>Add one thing to see your first figures. We never show zeros as if they were facts.</p><ol class="steps-list" style="text-align:left;max-width:380px;margin:0 auto 24px"><li><span>Upload a bank statement to see spending and savings</span></li><li><span>Upload SIP or stock files to see gain or loss</span></li><li><span>Or add a cash expense by hand</span></li></ol><div class="btn-row" style="justify-content:center"><a class="btn" href="#/onb/2">Add your data</a><a class="btn secondary" href="#/expenses">Add an expense</a></div></div>`);
 const d=mdata(S.mi),prev=mdata(S.mi-1);
 const HL=hold(),inv=totals(HL);
 const mInv=INVM[S.mi];
 const noMonth=!d;
 let top='';
 if(noMonth){top=`<div class="card empty" style="margin-bottom:16px">${ICO.empty}<h2>No records for ${MFULL[S.mi]} 2026</h2><p>You haven't added a statement or expense for this month. Your investments below are still current.</p><div class="btn-row" style="justify-content:center"><a class="btn" href="#/import/bank">Upload bank statement</a><button class="btn secondary" data-act="pickm" data-i="${LAST}">Back to November</button></div></div>`}
 else{const kept=d.saved/d.earn*100,diff=prev?d.saved-prev.saved:null,def=d.saved<0;const bigT=(def?'−':'')+R(d.saved);
  top=`<div class="grid g-dash"><section class="hero span-5 on-dark" aria-labelledby="ns-h"><p class="micro" id="ns-h">Net savings &middot; ${MFULL[S.mi]}</p><p class="big num ${lc(bigT)}" aria-label="${def?'minus ':''}${N(d.saved)} rupees">${bigT}</p>${def?'<p class="over-pill"><span>'+ICO.down+'Overspent</span> You spent more than you earned</p>':''}${diff!==null?`<p class="eq">${GL(diff,`${R(diff)} ${diff>=0?'more':'less'} than ${MFULL[S.mi-1]}`,false).replace('gl gain','gl').replace('gl loss','gl')}</p>`:''}<div class="meter${kept<=0?' zero':''}" role="img" aria-label="${kept<=0?'You kept nothing: spending was '+Math.abs(kept).toFixed(1)+' percent above earnings':'You kept '+kept.toFixed(0)+' percent of what you earned'}"><i style="width:${Math.max(0,kept)}%"></i></div><p class="eq">Earnings <span class="num">${R(d.earn)}</span> &minus; Spending <span class="num">${R(d.spend)}</span><br>Kept <span class="num">${kept<0?'−':''}${Math.abs(kept).toFixed(1)}%</span> of earnings</p></section>
  <div class="span-7 kpis"><div class="kpi"><span class="micro">Earnings</span>${vv(R(d.earn))}<span class="sub">Salary and credits tagged as income</span></div><div class="kpi"><span class="micro">Spending</span>${vv(R(d.spend))}${spark(d.weeks,'Spending by week of '+MFULL[S.mi]+': '+d.weeks.map((w,i)=>`week ${i+1} ${R(w)}`).join(', '))}<span class="sub">By week &middot; investment purchases not counted</span></div>
  <div class="kpi"><span class="micro">Total invested</span>${vv(R(inv.inv))}<span class="sub">From your SIP and stock files</span></div><div class="kpi"><span class="micro">Investment gain / loss</span>${vv(GL(inv.pl,signed(inv.pl)),'gl-v')}<span class="sub num">${pct(inv.pc)} on ${R(inv.inv)}</span></div></div></div>`}
 const spendCard=noMonth?'':`<section class="card span-6" aria-labelledby="cat-h"><div class="card-head"><div><h2 id="cat-h">Where it went</h2><p class="muted small">${MFULL[S.mi]} spending by category</p></div></div>${donut(d.cats,d.spend)}</section>`;
 const trendCard=`<section class="card span-6" aria-labelledby="tr-h"><div class="card-head"><div><h2 id="tr-h">Last 6 months</h2><p class="muted small">Spending against earnings. Select a month to jump to it.</p></div></div>${trend()}</section>`;
 const invView=S.scope==='all'?`<div class="kpis kpis3" style="margin-bottom:16px"><div class="kpi"><span class="micro">Invested</span>${vv(R(inv.inv))}</div><div class="kpi"><span class="micro">Current value</span>${vv(R(inv.val))}</div><div class="kpi"><span class="micro">Gain / loss</span>${vv(GL(inv.pl,signed(inv.pl)),'gl-v')}<span class="sub num">${pct(inv.pc)}</span></div></div>`:`<div class="kpis kpis3" style="margin-bottom:16px"><div class="kpi"><span class="micro">Added in ${MN[S.mi]}</span>${vv(mInv?R(mInv[0]):'—')}</div><div class="kpi"><span class="micro">Value change in ${MN[S.mi]}</span>${vv(mInv?GL(mInv[1],signed(mInv[1])):'—','gl-v')}</div><div class="kpi"><span class="micro">Holdings now</span>${vv(R(inv.val))}</div></div>`;
 const invCard=`<section class="card span-12" aria-labelledby="iv-h"><div class="card-head"><div><h2 id="iv-h">Investments</h2><p class="muted small">Values as of your last uploaded file (28/11/2026). No live prices.</p></div><div class="seg" role="group" aria-label="Investment period"><button aria-pressed="${S.scope==='month'}" data-act="scope" data-v="month">${MN[S.mi]} 2026</button><button aria-pressed="${S.scope==='all'}" data-act="scope" data-v="all">All time</button></div></div>${invView}${holdingsTable(HL,'All holdings with invested amount, current value and gain or loss')}<p class="small" style="margin-top:8px"><a class="lnk" href="#/investments">See SIPs and stocks separately</a></p></section>`;
 return shell('dashboard',head+onboardBanner()+top+`<div class="grid g-dash" style="margin-top:16px">${trendCard}${spendCard}${invCard}</div><p class="small muted" style="margin-top:20px">Net savings and investment gain or loss are separate numbers and are never added together.</p>`)};

/* ---------- expenses / investments / settings ---------- */
V.expenses=function(){
 const list=S.expenses.filter(e=>+e.date.slice(5,7)-1===S.mi).sort((a,b)=>b.date.localeCompare(a.date));const total=list.reduce((a,e)=>a+e.amount,0);
 const edit=S.editId&&S.expenses.find(e=>e.id===S.editId);
 return shell('expenses',`<div class="page-head"><div><h1>Expenses</h1><p>Cash and manual spending you entered. Bank transactions are added by upload.</p></div>${monthPicker()}</div>
 <div class="grid g-dash"><section class="card span-7" aria-labelledby="el-h"><div class="card-head"><h2 id="el-h">${MFULL[S.mi]} 2026</h2><span class="num" style="font-weight:600">${list.length?R(total)+' total':''}</span></div><p class="small muted" style="margin:-8px 0 12px">Manual entries only. Spending on the dashboard also includes bank imports. (Prototype: the dashboard figures are fixed sample data and do not change when you add an expense here.)</p>${list.length?`<ul class="list">${list.map(e=>`<li><div class="grow"><b class="wrap">${esc(e.note||e.cat)}</b><div class="small muted"><span class="num">${fdate(e.date)}</span> &middot; ${esc(e.cat)}</div></div><b class="num">${R(e.amount)}</b><button class="btn ghost sm" data-act="edit" data-id="${e.id}" aria-label="Edit ${esc(e.note||e.cat)}">Edit</button><button class="btn ghost sm" style="color:var(--c-loss)" data-act="del" data-id="${e.id}" aria-label="Delete ${esc(e.note||e.cat)}">Delete</button></li>`).join('')}</ul>`:`<div class="empty" style="padding:32px 8px">${ICO.empty}<h3>No expenses for ${MFULL[S.mi]}</h3><p>Add one on the right, or upload a bank statement.</p></div>`}</section>
 <section class="card span-5" aria-labelledby="ea-h"><h2 id="ea-h" style="margin-bottom:12px">${edit?'Edit expense':'Add an expense'}</h2>${expenseForm('page',edit||null)}</section></div>`)};
V.investments=function(){const HL=hold(),sips=HL.filter(h=>h.t==='sip'),stks=HL.filter(h=>h.t==='stk');
 const none=!hasData();
 return shell('investments',`<div class="page-head"><div><h1>Investments</h1><p>Values come from your uploaded files, as of 28/11/2026.</p></div><div class="btn-row"><a class="btn secondary sm" href="#/import/sip">Upload SIP file</a><a class="btn secondary sm" href="#/import/stock">Upload stock file</a></div></div>${none?`<div class="card empty">${ICO.empty}<h2>No investments yet</h2><p>Upload a SIP or stock holdings file to see invested amount, current value and gain or loss.</p><a class="btn" href="#/import/sip">Upload a file</a></div>`:`<section class="card" aria-labelledby="s-h"><h2 id="s-h" style="margin-bottom:12px">SIPs and mutual funds</h2>${holdingsTable(sips,'SIP holdings')}</section><section class="card" style="margin-top:16px" aria-labelledby="k-h"><h2 id="k-h" style="margin-bottom:12px">Stocks</h2>${holdingsTable(stks,'Stock holdings')}</section>`}`)};
V.settings=function(){return shell('settings',`<div class="page-head"><div><h1>Account</h1><p>${esc(S.user?.email||'asha@example.com')}</p></div></div><div class="grid"><section class="card" aria-labelledby="pr-h"><h2 id="pr-h" style="margin-bottom:12px">Your details</h2><dl class="kv"><dt>Name</dt><dd>${esc(S.user?.name||'Asha Menon')}</dd><dt>Monthly salary</dt><dd class="num">${R(85000)}</dd><dt>Annual CTC</dt><dd class="num">${R(1320000)}</dd><dt>Salary slip</dt><dd>${S.slip?esc(S.slip.name):'salary-slip-oct-2026.pdf'} <button class="btn ghost sm" data-act="delslip">Delete slip</button></dd><dt>Privacy</dt><dd><a href="#/consent">Read the privacy notice</a></dd></dl></section>
 <section class="card danger-zone" aria-labelledby="dz-h"><h2 id="dz-h">Delete all my data</h2><p class="muted" style="margin:6px 0 16px">Removes your account, salary slip, expenses, transactions and holdings. This can't be undone. Copies in encrypted backups are removed within 14 days.</p><button class="btn danger-o" data-act="deleteall">Delete everything&hellip;</button></section></div>
 <dialog id="dlg" aria-labelledby="dlg-h"><form method="dialog" data-form="deleteall" novalidate><h2 id="dlg-h">Delete everything?</h2><p class="muted" style="margin:8px 0 12px">This permanently removes:</p><ul style="margin:0 0 16px;padding-left:20px"><li>Your login and profile</li><li>Salary slip</li><li>All expenses, transactions and holdings</li></ul><div class="field"><label for="conf">Type <b class="num">DELETE</b> to confirm</label><input class="input num" id="conf" autocomplete="off" aria-describedby="conf-e"><div class="err" id="conf-e" hidden>${ICO.err}<span>Type DELETE exactly, in capitals.</span></div></div><div class="btn-row"><button class="btn danger" id="delgo">Delete all my data</button><button type="button" class="btn secondary" data-act="closedlg">Keep my data</button></div></form></dialog>`)};

/* ---------- router ---------- */
function route(){
 const h=location.hash.replace(/^#\/?/,'')||'login';const [path,qs]=h.split('?');const q=new URLSearchParams(qs||'');const [r,a]=path.split('/');
 const gated=['dashboard','expenses','investments','settings','onb','import','consent'];
 let html;
 if(gated.includes(r)&&!S.user){location.hash='#/login';return}
 if(['dashboard','expenses','investments','settings','onb','import'].includes(r)&&!S.consent&&!S.demo){location.hash='#/consent';return}
 if(r==='onb')html=a==='2'?V.onb2():V.onb1();
 else if(r==='import')html=V.import(a);
 else if(r==='dashboard')html=V.dashboard(q);
 else html=(V[r]||V.login)();
 $('#app').innerHTML=html;
 if(r!=='onb'&&r!=='import'){S.refused=false}
 const hd=$('h1');document.title=(hd?hd.textContent:'Finance Tracker')+' - Finance Tracker';
 if(S.lastRoute!==path){window.scrollTo(0,0);const m=$('#main');if(m&&!q.get('nofocus'))m.focus({preventScroll:true})}S.lastRoute=path;
 if(r==='dashboard'&&!q.get('s')&&hasData()&&!S.seenLoad){S.seenLoad=true;$('#app').innerHTML=shell('dashboard',skeleton());setTimeout(route,700)}
 buildProto();
 const es=$('#errsum');if(es&&S.focusErr){es.focus();S.focusErr=false}
}
function rerender(keepScroll){const y=scrollY;route();if(keepScroll)scrollTo(0,y)}
function buildProto(){$('#proto-panel').innerHTML=`<div><p class="micro">Jump to</p><a href="#/login">Sign in</a><a href="#/signup">Sign up</a><a href="#/reset">Reset password</a><a href="#/expired">Session timed out</a><a href="#/consent">Consent</a><a href="#/onb/1">Step 1</a><a href="#/onb/2">Step 2</a><a href="#/import/bank">Import bank file</a></div><div><p class="micro">Dashboard states</p><button data-act="demo" data-to="dashboard">Returning user (data)</button><a href="#/dashboard?s=loading">Loading</a><a href="#/dashboard?s=error">Error</a><button data-act="newuser">New user (empty)</button><button data-act="scn" data-v="loss">Deficit month + investment loss</button><button data-act="scn" data-v="stress">Stress: crore values, 60-char name</button><button data-act="scn" data-v="">Back to normal sample data</button></div>`}

/* ---------- validation ---------- */
function validate1(f){const e={};
 if(!f.name?.trim())e.name='Enter your full name.';
 const a=f.age?.trim();
 if(!a)e.age='Enter your age.';else if(!/^\d+$/.test(a))e.age='Age must be a whole number, like 28.';else if(+a<18)e.age='You must be 18 or older.';else if(+a>100)e.age='Age can be 100 at most.';
 const pos=(k,l)=>{const v=(f[k]||'').replace(/,/g,'').trim();if(!v)e[k]=`Enter your ${l}.`;else if(isNaN(+v))e[k]=`${l[0].toUpperCase()+l.slice(1)} must be a number, like 85000.`;else if(+v<=0)e[k]=`${l[0].toUpperCase()+l.slice(1)} must be more than zero.`};
 pos('salary','monthly salary');pos('ctc','annual CTC');
 if(!S.slip)e.slip='Add your salary slip (PDF, JPG or PNG).';
 return e}
function setSlip(f){const er=fileCheck(f,['pdf','jpg','jpeg','png'],10,'slip');if(er){S.errors={...S.errors,slip:er.msg};S.slip=null}else{S.slip=f;const{slip,...rest}=S.errors;S.errors=rest}rerender(true)}

/* ---------- events ---------- */
document.addEventListener('input',e=>{const t=e.target;if(t.id&&t.form&&t.closest('[data-form]')){const k=t.closest('[data-form]').dataset.form==='expense'?'x-'+t.name:t.name||t.id;S.form[k]=t.value}
 if(t.id==='conf'){$('#conf-e').hidden=true}});
document.addEventListener('change',e=>{const t=e.target;
 if(t.dataset.file){const f=t.files[0];if(!f)return;handleFile(t.dataset.file,{name:f.name,size:f.size})}
 if(t.dataset.map){S.imp.map[t.dataset.map]=t.value;rerender(true)}
 if(t.dataset.act==='msel'){S.mi=+t.value;rerender(true)}
 if(t.id==='consent')S.consent=t.checked;
 if(t.matches('[data-form] select')&&t.closest('[data-form]').dataset.form==='expense')S.form['x-cat']=t.value});
function handleFile(id,f){if(id==='slip')return setSlip(f);
 const type=S.imp.type;const er=fileCheck(f,['csv','xlsx'],10,'stmt');S.imp.file=f;
 if(er){S.imp.err={title:er.code==='pdf'?'PDF statements are not supported yet':er.code==='size'?'File is too big':"This file type can't be used",msg:er.msg};S.imp.stage='upload'}
 else{S.imp.err=null;S.imp.sc='good';S.imp.stage='map'}rerender();S.focusErr=true;if(S.imp.err){const es=$('#errsum');es&&es.focus()}}
['dragover','dragleave','drop'].forEach(ev=>document.addEventListener(ev,e=>{const d=e.target.closest('[data-drop]');if(!d)return;e.preventDefault();d.classList.toggle('over',ev==='dragover');if(ev==='drop'){const f=e.dataTransfer.files[0];if(f)handleFile(d.dataset.drop,{name:f.name,size:f.size})}}));

document.addEventListener('submit',e=>{const fm=e.target.closest('[data-form]');if(!fm)return;e.preventDefault();const k=fm.dataset.form;S.focusErr=true;
 if(k==='login'){const em=S.form.email||'',pw=S.form.pw||'';S.errors={};
  if(!/^\S+@\S+\.\S+$/.test(em))S.errors.email='Enter a valid email, like asha@example.com.';
  if(!pw)S.errors.pw='Enter your password.';
  if(!Object.keys(S.errors).length){if(pw==='demo-pass-1'){S.user={email:em,name:'Asha'};S.demo=true;S.consent=true;S.expenses=seedExp();S.form={};return void(location.hash='#/dashboard')}S.errors={form:'Email or password is incorrect. Check them and try again.'}}
  return rerender()}
 if(k==='signup'){const em=S.form.email||'',pw=S.form.pw||'';S.errors={};
  if(!/^\S+@\S+\.\S+$/.test(em))S.errors.email='Enter a valid email, like asha@example.com.';
  if(pw.length<10)S.errors.pw=`Password needs at least 10 characters. You have ${pw.length}.`;
  if(Object.keys(S.errors).length)return rerender();S.user={email:em,name:''};S.demo=false;S.consent=false;S.expenses=[];S.imports={};S.slip=null;S.form={};return void(location.hash='#/consent')}
 if(k==='reset'){S.errors={};if(!/^\S+@\S+\.\S+$/.test(S.form.email||'')){S.errors.email='Enter a valid email, like asha@example.com.';return rerender()}S.resetSent=true;return rerender()}
 if(k==='consent'){if(!S.consent){S.errors={consent:'Tick the box to agree before you continue. Without it we cannot store anything.'};return rerender()}S.errors={};return void(location.hash='#/onb/1')}
 if(k==='step1'){const f=S.form;S.errors=validate1(f);
  if(/^\d+$/.test((f.age||'').trim())&&+f.age<18){S.form={};S.slip=null;S.errors={};S.refused=true;S.focusErr=false;return rerender()}
  if(Object.keys(S.errors).length)return rerender();S.user.name=f.name.trim().split(' ')[0];S.step1Saved=true;S.errors={};return void(location.hash='#/onb/2')}
 if(k==='expense'){const f=S.form;const ctx=fm.dataset.ctx;const er={};
  const m=(f['x-date']??'27/11/2026').match(/^(\d{2})\/(\d{2})\/(\d{4})$/);if(!m||+m[2]<1||+m[2]>12||+m[1]<1||+m[1]>31)er['x-date']='Use dd/mm/yyyy, like 27/11/2026.';
  const am=(f['x-amount']||'').replace(/,/g,'');if(!am)er['x-amount']='Enter an amount.';else if(isNaN(+am)||+am<=0)er['x-amount']='Amount must be a number above zero.';
  S.errors=er;if(Object.keys(er).length){S.focusErr=false;rerender(true);const bad=$('[aria-invalid=true]');bad&&bad.focus();return}
  const rec={date:`${m[3]}-${m[2]}-${m[1]}`,amount:+am,cat:f['x-cat']||CATN[0],note:f['x-note']||''};
  if(fm.dataset.id){Object.assign(S.expenses.find(x=>x.id==fm.dataset.id),rec);S.editId=null;toast('Expense updated')}else{S.expenses.push({id:S.nextId++,...rec});toast(`Added ${R(rec.amount)} to ${rec.cat}`)}
  if(ctx==='onb')S.step2Done=true;
  for(const key of Object.keys(S.form))if(key.startsWith('x-'))delete S.form[key];S.errors={};
  const mm=+m[2]-1;if(ctx==='page'&&mm<=LAST)S.mi=mm;return rerender(true)}
 if(k==='deleteall'){if($('#conf').value!=='DELETE'){$('#conf-e').hidden=false;$('#conf').setAttribute('aria-invalid','true');$('#conf').focus();return}
  const b=$('#delgo');b.disabled=true;b.textContent='Deleting…';setTimeout(()=>{S.user=null;S.demo=false;S.imports={};S.expenses=[];S.slip=null;S.consent=false;S.form={};S.step2Done=false;location.hash='#/goodbye'},1100)}});

const ACT={
 signout(){S.sc=null;S.user=null;S.demo=false;S.seenLoad=false;S.form={};S.errors={}},
 showpw(el){const i=$('#'+el.dataset.id);const s=i.type==='password';i.type=s?'text':'password';el.textContent=s?'Hide':'Show';el.setAttribute('aria-pressed',s)},
 focusf(el,e){e.preventDefault();const t=$('#'+el.dataset.id)||$('#file-slip');t&&t.focus()},
 slip(el){const v=el.dataset.v;setSlip(v==='ok'?{name:'salary-slip-oct-2026.pdf',size:2*1048576}:v==='exe'?{name:'payslip-viewer.exe',size:3*1048576}:{name:'salary-scan.png',size:25*1048576})},
 rmslip(){S.slip=null;rerender(true)},
 fill1(){S.form={name:'Asha Menon',age:'28',salary:'85000',ctc:'1320000'};S.errors={};S.slip={name:'salary-slip-oct-2026.pdf',size:2*1048576};rerender(true)},
 fill17(){S.form={name:'Test User',age:'17',salary:'30000',ctc:'400000'};S.errors={};S.slip={name:'slip.pdf',size:1048576};rerender(true)},
 retry18(){S.refused=false;S.form={};S.errors={}},
 skip2(){S.step2Done=false;toast('Setup paused. Pick it up from the dashboard any time.')},
 finish2(){S.step2Done=true},
 tpl(el,e){e.preventDefault();const t=el.dataset.t;download(`${t}-template.csv`,TEMPLATES[t])},
 imp(el){const v=el.dataset.v,I=S.imp;
  const files={good:{name:'bank-statement-nov-2026.csv',size:410000},dupe:{name:'bank-statement-nov-2026.csv',size:410000},pdf:{name:'statement-nov.pdf',size:900000},big:{name:'all-years.xlsx',size:14*1048576},rows:{name:'ten-years.csv',size:9*1048576},bad:{name:'scanned-export.csv',size:52000}}[v];
  I.file=files;I.err=null;
  if(v==='pdf'||v==='big')return handleFile('imp',files);
  if(v==='rows'){I.err={title:'Too many rows',msg:'This file has about 31,400 rows. The limit is about 20,000. Split it by year and upload the parts separately.'};return rerender()}
  if(v==='bad'){I.stage='fail';return rerender()}
  I.sc=v;I.stage='map';rerender()},
 'tomap-review'(el){if(el.getAttribute('aria-disabled')==='true'){say('Match all required fields first');return}S.imp.stage='review';rerender()},
 rows(el){S.imp.onlyBad=el.dataset.v==='bad';rerender(true)},
 cancelimp(){const t=S.imp.type;S.imp=null;location.hash='#/onb/2'},
 again(){S.imp.stage='upload';S.imp.err=null;rerender()},
 confirmimp(el){if(el.getAttribute('aria-disabled')==='true'){say('Nothing new to import');return}const I=S.imp;S.imports[I.type]={count:I.count};S.step2Done=true;I.stage='done';rerender()},
 mprev(el){if(S.mi>0){S.mi--;rerender(true)}},mnext(el){if(S.mi<LAST){S.mi++;rerender(true)}},
 pickm(el){S.mi=+el.dataset.i;if(location.hash.includes('?'))location.hash='#/dashboard';rerender()},
 scope(el){S.scope=el.dataset.v;rerender(true)},
 retry(){S.seenLoad=false},
 edit(el){S.editId=+el.dataset.id;S.form={};rerender(true)},canceledit(){S.editId=null;S.form={};S.errors={};rerender(true)},
 del(el){const id=+el.dataset.id;const i=S.expenses.findIndex(x=>x.id===id);S.lastDel={i,e:S.expenses[i]};S.expenses.splice(i,1);toast('Expense deleted',true);rerender(true)},
 undo(){if(S.lastDel){S.expenses.splice(S.lastDel.i,0,S.lastDel.e);S.lastDel=null;$('#toast-host').innerHTML='';rerender(true)}},
 delslip(){S.slip=null;toast('Salary slip deleted')},
 deleteall(){$('#dlg').showModal();$('#conf').focus()},closedlg(){$('#dlg').close()},
 demo(el){S.sc=null;S.mi=LAST;S.user={email:'asha@example.com',name:'Asha'};S.demo=true;S.consent=true;S.expenses=S.expenses.length?S.expenses:seedExp();location.hash='#/'+el.dataset.to;rerender()},
 coll(el){S.sbc=!S.sbc;const app=$('#appshell');app.classList.toggle('collapsed',S.sbc);el.setAttribute('aria-expanded',String(!S.sbc));el.title=S.sbc?'Expand sidebar':'Collapse sidebar';$('.lbl',el).textContent=S.sbc?'Expand sidebar':'Collapse sidebar'},
 scn(el){S.user=S.user||{email:'asha@example.com',name:'Asha'};S.demo=true;S.consent=true;S.seenLoad=true;S.expenses=S.expenses.length?S.expenses:seedExp();S.sc=el.dataset.v||null;S.mi=S.sc==='loss'?9:LAST;$('#proto').open=false;if(location.hash==='#/dashboard')rerender();else location.hash='#/dashboard'},
 newuser(){S.user={email:'rahul@example.com',name:''};S.demo=false;S.consent=true;S.imports={};S.expenses=[];S.step2Done=false;S.mi=LAST;location.hash='#/dashboard?s=empty';$('#proto').open=false;rerender()}
};
document.addEventListener('click',e=>{const el=e.target.closest('[data-act]');if(!el||el.tagName==='SELECT'||el.tagName==='OPTION')return;const f=ACT[el.dataset.act];if(f){if(el.tagName==='A'&&el.getAttribute('href')==='#')e.preventDefault();f(el,e);if(el.tagName==='A'&&el.getAttribute('href')===location.hash){rerender()}}});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&$('#proto').open)$('#proto').open=false});
window.addEventListener('hashchange',()=>{S.errors={};route()});
route();
