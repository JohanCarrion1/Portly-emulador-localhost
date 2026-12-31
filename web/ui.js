'use strict';
const $=id=>document.getElementById(id), key=location.hash.slice(1);
let projects=[], name='', mobile, tab='home', folder='', file='', entries=[], page=1, timer;
function error(e){
  $('error').textContent=e.message||e;
  $('error').hidden=false;
  clearTimeout(timer);
  timer=setTimeout(()=>$('error').hidden=true,6500);
}
window.onunhandledrejection=e=>error(e.reason);
async function api(op,args={}){
  const res=await fetch('/',{method:'POST',headers:{'X-Portly':key},body:JSON.stringify({name,op,...args})});
  if(!res.ok) throw Error('Abre de nuevo Portly');
  const result=await res.json();
  if(result.error)throw Error(result.error);
  return result.data;
}
function el(tag,text,click){
  const node=document.createElement(tag);
  node.textContent=text;
  if(click)node.onclick=click;
  return node;
}
const paths=['M3 10L12 3L21 10V21H15V14H9V21H3Z','M2 6V20H22V7H11L9 4H2Z','M6 3V17M18 7Q18 13 6 13 M6 3a2 2 0 1 0 .01 0M18 3a2 2 0 1 0 .01 0M6 17a2 2 0 1 0 .01 0','M4 5L11 12L4 19M12 19H21'];
const nav=[...document.querySelectorAll('nav button')];
nav.forEach((b,i)=>{
  b.insertAdjacentHTML('afterbegin','<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="'+paths[i]+'"/></svg>');
  b.onclick=()=>show(b.dataset.tab);
});
async function refresh(){
  const data=await api('list');
  projects=data.projects;mobile=data.mobile;
  $('root').textContent='Carpeta de proyectos · '+data.root;
  $('platform').textContent=mobile?'Portly · Android':'Portly · Local';
  $('clone').hidden=mobile;
  $('shell').hidden=mobile;
  $('hint').textContent=mobile?'Vista estática de index.html. Para npm usa la edición Termux.':'Los comandos se ejecutan con tus permisos. Usa solo proyectos de confianza. El puerto depende del script.';
  if(!projects.some(p=>p.name===name))name=projects[0]?.name||'';
  $('project').replaceChildren(...projects.map(p=>new Option(p.name,p.name)));
  $('project').value=name;
  cards();
}
function cards(){
  const active=projects.filter(p=>p.active);
  $('summary').textContent=active.length?active.map(p=>p.name).join(' · '):'Tu espacio de desarrollo';
  $('count').textContent=projects.length+' proyectos · '+active.length+' en ejecución';
  $('cards').replaceChildren();
  for(const p of projects.filter(x=>x.name.toLowerCase().includes($('search').value.toLowerCase()))){
    const row=el('div','');row.className='row';
    const title=el('strong',p.name);
    title.append(el('small',(p.git?'Git · ':'')+(p.scripts.length?'npm':'Local')+(p.active?' · Activo':'')));
    row.append(el('span',p.active?'●':'◇'),title,el('button','Archivos',()=>show('files',p.name)),
      el('button',p.active?'Ver':'▷ Iniciar',async()=>{
        await show('term',p.name);
        if(!p.active)await run(false,false,true);
      }));
    $('cards').append(row);
  }
}
$('search').oninput=cards;
$('refresh').onclick=refresh;
for(const b of document.querySelectorAll('[data-cmd]')){
  b.onclick=()=>{
    if(b.dataset.cmd.startsWith('git pull')&&!confirm('¿Actualizar la rama local desde su remoto?'))return;
    $('cmd').value=b.dataset.cmd;
    return run(true);
  };
}
$('project').onchange=()=>show(tab,$('project').value);
$('add').onclick=()=>show('git');
async function show(next,selected=name){
  name=selected;
  await refresh();
  if(!name&&['term','files'].includes(next)){next='git';error('Importa un proyecto primero');}
  tab=next;
  for(const b of nav){
    const active=b.dataset.tab===tab;
    b.classList.toggle('active',active);
    $(b.dataset.tab).hidden=!active;
    if(active)$('heading').textContent=b.textContent;
  }
  $('project').hidden=!name||tab==='git';
  if(tab==='files')await browse('');
  if(tab==='term'){
    const scripts=projects.find(p=>p.name===name).scripts;
    $('tools').hidden=mobile||!projects.find(p=>p.name===name).git;
    const choices=[new Option('Sitio estático','static')];
    if(!mobile){
      choices.push(new Option('npm install','install'),...scripts.map(s=>new Option('npm run '+s,'script:'+s)));
    }
    $('mode').replaceChildren(...choices);
    const def=scripts.find(s=>s==='dev')||scripts.find(s=>s==='start');
    if(def&&!mobile)$('mode').value='script:'+def;
    $('log').textContent='';$('open').hidden=true;
    await logs();
  }
  window.scrollTo(0,0);
}
async function browse(path){
  entries=await api('files',{path});folder=path;file='';
  $('crumb').textContent=name+'/'+folder;
  $('filter').value='';$('editor').hidden=true;$('tree').hidden=false;
  paint();
}
function paint(){
  $('tree').replaceChildren();
  for(const item of entries.filter(f=>f.name.toLowerCase().includes($('filter').value.toLowerCase()))){
    const path=folder+item.name;
    const b=el('button','',async()=>{
      if(item.dir)return browse(path+'/');
      $('code').value=await api('read',{path});
      file=path;$('crumb').textContent=file;$('editor').hidden=false;$('tree').hidden=true;
    });
    b.className='row';
    b.append(el('span',item.dir?'▸':'‹›'),el('strong',item.name),el('small',item.dir?'Carpeta':Math.ceil(item.size/1024)+' KB'));
    $('tree').append(b);
  }
}
$('filter').oninput=paint;
$('up').onclick=()=>browse(file?folder:folder.replace(/[^/]+\/$/,''));
$('save').onclick=async()=>{
  if(file&&confirm('¿Guardar cambios en '+file+'?')){
    await api('save',{path:file,text:$('code').value});await browse(folder);
  }
};
async function repositories(n){
  const rows=await api('repos',{page:n,token:$('token').value.trim()});
  page=n;if(n===1)$('repos').replaceChildren();
  for(const r of rows){
    const button=el('button',r,()=>{
      $('url').value='https://github.com/'+r;$('branch').value='';$('alias').value='';window.scrollTo(0,0);
    });
    button.className='row';$('repos').append(button);
  }
  $('more').hidden=rows.length<50;
}
$('connect').onclick=()=>repositories(1);
$('more').onclick=()=>repositories(page+1);
$('forget').onclick=()=>{$('token').value='';$('repos').replaceChildren();$('more').hidden=true;};
for(const op of ['clone','download'])$(op).onclick=async()=>{
  $('progress').textContent='Importando…';
  try{
    const imported=await api(op,Object.fromEntries(['url','branch','alias','token'].map(id=>[id,$(id).value.trim()])));
    await show('files',imported);
  }finally{$('progress').textContent='';}
};
async function logs(){
  const previous=name, data=await api('log');
  if(previous!==name||tab!=='term')return;
  $('status').textContent=data.active?'● En ejecución':'Detenido';
  if($('log').textContent!==data.text){
    $('log').textContent=data.text;$('log').scrollTop=$('log').scrollHeight;
  }
  const url=data.text.match(/https?:\/\/(?:localhost|127\.0\.0\.1):\d+/);
  $('open').hidden=!url||!data.active;
  if(url)$('open').href=url[0];
}
const trusted=new Set();
async function run(shell=false,restart=false,auto=false){
  const action=$('mode').value;
  const mode=shell?'shell':action.split(':')[0];
  const cmd=shell?$('cmd').value:action.slice(7);
  if(mode!=='static'&&!trusted.has(name)){
    if(!confirm('Este proyecto podrá ejecutar código con tus permisos. ¿Confías en '+name+'?'))return;
    trusted.add(name);
  }
  if(restart)await api('stop');
  await api('run',{mode,cmd,auto,port:$('port').value});
  await logs();
}
$('run').onclick=()=>run();
$('restart').onclick=()=>run(false,true);
$('stop').onclick=async()=>{await api('stop');await logs();};
$('shell').onsubmit=e=>{e.preventDefault();return run(true);};
setInterval(()=>{if(tab==='term')logs().catch(error);},1200);
show('home');
