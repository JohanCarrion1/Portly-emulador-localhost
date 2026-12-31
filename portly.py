import base64, collections, io, json, mimetypes, os, re, secrets, shutil, signal
import subprocess as sp, sys, tempfile, threading, time, urllib.request as net
import webbrowser, zipfile
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, quote

ROOT = Path.home() / 'Portly'
KEY = secrets.token_urlsafe(32)
jobs = {}
logs = {}
lock = threading.Lock()
server = None
mobile = False

def check(ok, error='Solicitud inválida'):
    if not ok:
        raise ValueError(error)

def child(base, name):
    path = (base / name).resolve()
    check(path.is_relative_to(base) and '.git' not in path.relative_to(base).parts)
    return path

def repo(url):
    m = re.fullmatch(r'(?:https://)?github\.com/([\w-]+)/([\w.-]+?)(?:\.git)?/?', url.strip(), re.ASCII)
    check(m and m[2] not in ('.','..'), 'Usa https://github.com/usuario/repositorio')
    return '/'.join(m.groups())

class Redirect(net.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, url):
        check(url.startswith('https://codeload.github.com/'))
        return net.Request(url)

def github(endpoint, token):
    headers = {'User-Agent':'Portly'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    request = net.Request('https://api.github.com/'+endpoint,headers=headers)
    with net.build_opener(Redirect()).open(request,timeout=45) as result:
        data = result.read(100_000_001)
        check(len(data)<=100_000_000,'Descarga superior a 100 MB')
        return data

def unpack(data, dest):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        check(len(z.infolist())<50000 and sum(i.file_size for i in z.infolist())<500_000_000,'ZIP demasiado grande')
        for entry in z.infolist():
            name = entry.filename.partition('/')[2]
            if not name or entry.is_dir():
                continue
            check('\\' not in name and ':' not in name and '..' not in name.split('/'))
            path = child(dest,name)
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as f:
                f.write(z.read(entry))

def install(d):
    slug = repo(d['url'])
    branch = d.get('branch','').strip()
    check(not branch or re.fullmatch(r'[\w][\w./-]*',branch),'Rama inválida')
    token = d.get('token','')
    name = d.get('alias','').strip() or slug.split('/')[1]
    check(re.fullmatch(r'[\w-][\w.-]*',name),'Nombre inválido')
    target = child(ROOT,name)
    check(not target.exists(),'Ese proyecto ya existe. Cambia el nombre local.')
    with tempfile.TemporaryDirectory(dir=ROOT.parent) as tmp:
        out = Path(tmp).resolve()/'project'
        if d['op']=='clone':
            check(not mobile,'Usa Descargar en Android')
            env = dict(os.environ,GIT_TERMINAL_PROMPT='0')
            if token:
                auth = base64.b64encode(('x-access-token:'+token).encode()).decode()
                env.update(GIT_CONFIG_COUNT='1',GIT_CONFIG_KEY_0='http.https://github.com/.extraheader',
                           GIT_CONFIG_VALUE_0='Authorization: Basic '+auth)
            args = ['git','-c','credential.helper=','clone']
            if branch:
                args += ['--branch',branch]
            res = sp.run(args+['https://github.com/'+slug+'.git',str(out)],env=env,capture_output=True,timeout=300)
            check(res.returncode==0,'No se pudo clonar. Revisa Git, permisos y rama.')
        else:
            out.mkdir()
            unpack(github('repos/'+slug+'/zipball'+('/'+quote(branch,safe='') if branch else ''),token),out)
        check(not target.exists())
        out.rename(target)
    return name

def read(path):
    check(path.is_file() and path.stat().st_size<1_000_000,'Solo texto de hasta 1 MB')
    return path.read_text(encoding='utf8')

def scripts(p):
    try:
        return list(json.loads(read(child(p,'package.json')))['scripts'])
    except Exception:
        return []

class Static(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            path = child(self.server.base,unquote(self.path.split('?')[0]).lstrip('/'))
            if path.is_dir():
                path = child(self.server.base,str(path/'index.html'))
            check(not any(x.startswith('.') for x in path.relative_to(self.server.base).parts))
            data = path.read_bytes()
        except Exception:
            return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type',mimetypes.guess_type(str(path))[0] or 'application/octet-stream')
        self.end_headers()
        self.wfile.write(data)

def running(p):
    j = jobs.get(p)
    return bool(j and (isinstance(j,ThreadingHTTPServer) or j.poll() is None))

def stop(p):
    if not running(p):
        return
    j = jobs[p]
    if isinstance(j,ThreadingHTTPServer):
        j.shutdown()
        j.server_close()
    elif os.name=='nt':
        sp.run(['taskkill','/F','/T','/PID',str(j.pid)],capture_output=True)
    else:
        os.killpg(j.pid,signal.SIGTERM)
        try:
            j.wait(timeout=2)
        except sp.TimeoutExpired:
            os.killpg(j.pid,signal.SIGKILL)
    jobs.pop(p,None)
    logs[p].append('Detenido')

def launch(p,d):
    check(not running(p),'Detén primero el proceso activo')
    mode = d['mode']
    port = int(d.get('port') or 0)
    check(port==0 or 1024<=port<=65535,'Puerto fuera de rango')
    buf = logs[p] = collections.deque(maxlen=500)
    if mode=='static':
        srv = ThreadingHTTPServer(('127.0.0.1',port),Static)
        srv.base = p
        jobs[p] = srv
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        buf.append('http://127.0.0.1:'+str(srv.server_port))
        return
    check(not mobile,'Este comando requiere la edición de escritorio o Termux')
    cmd = d.get('cmd','').strip()
    if mode=='script':
        check(cmd in scripts(p) and re.fullmatch(r'[\w.:/-]+',cmd))
        cmd='npm run '+cmd
        if d.get('auto') and not (p/'node_modules').exists():
            cmd='npm install && '+cmd
    elif mode=='install':
        cmd='npm install'
    else:
        check(mode=='shell' and cmd)
    env = {k:v for k,v in os.environ.items() if k.upper() not in ('GH_TOKEN','GITHUB_TOKEN')}
    if port:
        env['PORT']=str(port)
    buf.append('$ '+cmd)
    proc = jobs[p] = sp.Popen(cmd,cwd=p,env=env,shell=True,stdout=sp.PIPE,stderr=sp.STDOUT,
                              stdin=sp.DEVNULL,start_new_session=os.name!='nt')
    def collect():
        for line in proc.stdout:
            buf.append(re.sub(r'\x1b\[[0-9;]*m','',line.decode(errors='replace').rstrip())[:4000])
        buf.append('Salida · '+str(proc.wait()))
    threading.Thread(target=collect,daemon=True).start()

def api(d):
    op = d['op']
    if op=='list':
        return dict(mobile=mobile,root=str(ROOT),projects=[
            dict(name=p.name,scripts=scripts(p),active=running(p),git=(p/'.git').is_dir())
            for p in sorted(ROOT.iterdir()) if p.is_dir() and not p.is_symlink() and not p.name.startswith('.')])
    if op=='repos':
        check(d.get('token'),'Introduce tu token')
        return [x['full_name'] for x in json.loads(github('user/repos?sort=updated&per_page=50&page='+str(int(d['page'])),d['token']))]
    if op in ('clone','download'):
        return install(d)
    p = child(ROOT,d['name'])
    check(p.parent==ROOT and p.is_dir())
    file = child(p,d.get('path',''))
    if op=='files':
        return [dict(name=f.name,dir=f.is_dir(),size=f.stat().st_size) for f in
                sorted(file.iterdir(),key=lambda x:(not x.is_dir(),x.name.lower()))
                if not f.is_symlink() and f.name not in ('.git','node_modules')]
    if op=='read':
        return read(file)
    if op=='save':
        check(file.is_file())
        file.write_text(d['text'],encoding='utf8')
        return True
    if op=='log':
        return dict(active=running(p),text='\n'.join(logs.get(p,[])))
    with lock:
        if op=='stop':
            stop(p)
        elif op=='run':
            launch(p,d)
        else:
            raise ValueError('Acción desconocida')
    return True

class App(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,data,mime):
        self.send_response(200)
        self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Security-Policy',"default-src 'self'; base-uri 'none'; form-action 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        name = self.path[1:] or 'index.html'
        if self.headers.get('Host')!=self.server.host or name not in ('index.html','ui.js','style.css','icon.png'):
            return self.send_error(404)
        if mobile:
            from resources import assets
            data = assets[name]
        else:
            data = (Path(__file__).parent/'web'/name).read_bytes()
        self.reply(data,mimetypes.guess_type(name)[0] or 'application/octet-stream')
    def do_POST(self):
        if (self.headers.get('Host')!=self.server.host or self.headers.get('Origin')!='http://'+self.server.host
            or self.headers.get('X-Portly')!=KEY):
            return self.send_error(403)
        try:
            n=int(self.headers['Content-Length'])
            check(0<n<6_000_000)
            result={'data':api(json.loads(self.rfile.read(n)))}
        except Exception as e:
            result={'error':str(e) or 'Error'}
        self.reply(json.dumps(result).encode(),'application/json')

def start(android=None):
    global ROOT,server,mobile
    if not server:
        if android:
            mobile=True
            ROOT=Path(android)/'Portly'
        ROOT.mkdir(exist_ok=True)
        ROOT=ROOT.resolve()
        server=ThreadingHTTPServer(('127.0.0.1',0),App)
        server.host='127.0.0.1:'+str(server.server_port)
        threading.Thread(target=server.serve_forever,daemon=True).start()
    return 'http://'+server.host+'/#'+KEY

if __name__=='__main__':
    url=start()
    print('Portly · Mantén esta ventana abierta. Ctrl+C para salir.\n'+url,flush=True)
    try:
        if 'com.termux' in os.environ.get('PREFIX','') and shutil.which('termux-open-url'):
            sp.run(['termux-open-url',url])
        else:
            webbrowser.open(url)
        while True: time.sleep(2)
    except KeyboardInterrupt:
        for p in list(jobs): stop(p)
