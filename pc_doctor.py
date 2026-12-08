import tkinter as tk
import smart_probe
import client_report
import webbrowser
from tkinter import ttk, filedialog, messagebox
import subprocess, json, threading, queue, platform, datetime, html, sys, base64

BG='#090c12'; PANEL='#151b25'; TEXT='#e5edf6'; MUTED='#9aaabd'; BLUE='#39bdf8'

def ps(script):
    if platform.system()!='Windows': raise RuntimeError('Consulta disponivel somente no Windows.')
    p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-EncodedCommand',base64.b64encode(('[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; $ErrorActionPreference="Stop"; '+script).encode('utf-16-le')).decode('ascii')],capture_output=True,encoding='utf-8',errors='replace',timeout=70,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if p.returncode: raise RuntimeError(p.stderr.strip() or 'Falha na consulta')
    return json.loads(p.stdout.strip() or 'null')

SCRIPTS={
'Hardware': r'''$c=Get-CimInstance Win32_ComputerSystem; $o=Get-CimInstance Win32_OperatingSystem; $p=Get-CimInstance Win32_Processor; $b=Get-CimInstance Win32_BaseBoard; [pscustomobject]@{Computador=$c.Name; Fabricante=$c.Manufacturer; Modelo=$c.Model; Windows=$o.Caption; CPU=($p.Name -join '; '); RAM_GB=[math]::Round($c.TotalPhysicalMemory/1GB,2); RAM_Livre_GB=[math]::Round($o.FreePhysicalMemory/1MB,2); PlacaMae=($b.Product -join '; '); BIOS=(Get-CimInstance Win32_BIOS).SMBIOSBIOSVersion; UltimaInicializacao=$o.LastBootUpTime.ToString('yyyy-MM-dd HH:mm:ss')} | ConvertTo-Json -Depth 4''',
'Armazenamento': r'''$d=@(Get-PhysicalDisk | ForEach-Object { $disk=$_; $r=$null; $err=$null; try {$r=$disk | Get-StorageReliabilityCounter -ErrorAction Stop} catch {$err=$_.Exception.Message}; [pscustomobject]@{Modelo=$disk.FriendlyName; Serial=$disk.SerialNumber; Tipo=[string]$disk.MediaType; Barramento=[string]$disk.BusType; Capacidade_GB=[math]::Round($disk.Size/1GB,2); Estado=[string]$disk.HealthStatus; Operacao=($disk.OperationalStatus -join ', '); Temperatura=$r.Temperature; DesgastePercentual=$r.Wear; HorasLigado=$r.PowerOnHours; ErrosLeituraNaoCorrigidos=$r.ReadErrorsUncorrected; ErrosGravacaoNaoCorrigidos=$r.WriteErrorsUncorrected; Limitacao=$err} }); $v=@(Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' | Select-Object DeviceID,VolumeName,@{n='Total_GB';e={[math]::Round($_.Size/1GB,2)}},@{n='Livre_GB';e={[math]::Round($_.FreeSpace/1GB,2)}}); [pscustomobject]@{Discos=$d; Volumes=$v} | ConvertTo-Json -Depth 6''',
'Desligamentos': r'''$h=@{LogName='System';StartTime=(Get-Date).AddDays(-DAYS);Id=41,6008,1074,1001}; try {$e=@(Get-WinEvent -FilterHashtable $h -MaxEvents 300 -ErrorAction Stop | Where-Object {($_.Id -eq 41 -and $_.ProviderName -eq 'Microsoft-Windows-Kernel-Power') -or ($_.Id -eq 6008 -and $_.ProviderName -eq 'EventLog') -or ($_.Id -eq 1074 -and $_.ProviderName -eq 'User32') -or ($_.Id -eq 1001 -and $_.ProviderName -match 'WER-SystemErrorReporting|BugCheck')} | Select-Object @{n='Data';e={$_.TimeCreated.ToString('yyyy-MM-dd HH:mm:ss')}},Id,ProviderName,Message)} catch {if($_.FullyQualifiedErrorId -like 'NoMatchingEventsFound*'){$e=@()}else{throw}}; ConvertTo-Json -InputObject $e -Depth 4''',
'Erros do Windows': r'''$h=@{LogName='System';StartTime=(Get-Date).AddDays(-DAYS);Level=1,2,3}; try {$e=@(Get-WinEvent -FilterHashtable $h -MaxEvents 300 -ErrorAction Stop | Select-Object @{n='Data';e={$_.TimeCreated.ToString('yyyy-MM-dd HH:mm:ss')}},Id,ProviderName,LevelDisplayName,Level,Message)} catch {if($_.FullyQualifiedErrorId -like 'NoMatchingEventsFound*'){$e=@()}else{throw}}; ConvertTo-Json -InputObject $e -Depth 4''',
'Erros de disco': r'''$h=@{LogName='System';StartTime=(Get-Date).AddDays(-DAYS);Level=1,2,3}; try {$e=@(Get-WinEvent -FilterHashtable $h -ErrorAction Stop | Where-Object {$_.ProviderName -match '^(disk|Ntfs|Microsoft-Windows-Ntfs|storahci|stornvme|storport|Microsoft-Windows-StorPort|iaStor.*|volmgr)$'} | Select-Object -First 300 @{n='Data';e={$_.TimeCreated.ToString('yyyy-MM-dd HH:mm:ss')}},Id,ProviderName,LevelDisplayName,Level,Message)} catch {if($_.FullyQualifiedErrorId -like 'NoMatchingEventsFound*'){$e=@()}else{throw}}; ConvertTo-Json -InputObject $e -Depth 4''',
'Componentes': r'''$cpu=@(Get-CimInstance Win32_Processor | Select-Object Manufacturer,Name,NumberOfCores,NumberOfLogicalProcessors); $ram=@(Get-CimInstance Win32_PhysicalMemory | Select-Object Manufacturer,PartNumber,DeviceLocator,@{n='Capacidade_GB';e={[math]::Round($_.Capacity/1GB,2)}},Speed,ConfiguredClockSpeed); $gpu=@(Get-CimInstance Win32_VideoController | Select-Object Name,AdapterCompatibility,VideoProcessor,DriverVersion); $board=@(Get-CimInstance Win32_BaseBoard | Select-Object Manufacturer,Product,Version); $disk=@(Get-CimInstance Win32_DiskDrive | Select-Object Manufacturer,Model,InterfaceType,@{n='Capacidade_GB';e={[math]::Round($_.Size/1GB,2)}}); [pscustomobject]@{Processadores=$cpu; Memorias=$ram; PlacasDeVideo=$gpu; PlacasMae=$board; Discos=$disk} | ConvertTo-Json -Depth 6'''
}

def pretty(value):
    if value is None: return 'Indisponivel'
    if isinstance(value,dict): return '\n'.join(f'{k}: {pretty(v)}' for k,v in value.items())
    if isinstance(value,list): return '\n\n'.join(pretty(v) for v in value) if value else 'Nenhum registro retornado.'
    return str(value)

COLORS={'OK':'#4ade80','Atenção':'#facc15','Crítico':'#fb7185','Indisponível':'#94a3b8','Aguardando':MUTED}
LABELS={'Manufacturer':'Fabricante informado','Name':'Modelo / nome','NumberOfCores':'Núcleos','NumberOfLogicalProcessors':'Processadores lógicos','PartNumber':'Código do módulo','DeviceLocator':'Slot','Capacidade_GB':'Capacidade (GiB)','Speed':'Velocidade nominal','ConfiguredClockSpeed':'Velocidade configurada','AdapterCompatibility':'Fabricante informado','VideoProcessor':'Processador gráfico','DriverVersion':'Versão do driver','Product':'Modelo','Version':'Versão','Model':'Modelo','InterfaceType':'Interface'}
def rows(v):
    return v if isinstance(v,list) else [v] if isinstance(v,dict) else []
def number(v):
    try: return float(v)
    except (TypeError,ValueError): return None
def low_space(d):
    total=number(d.get('Total_GB'));free=number(d.get('Livre_GB'))
    return bool(total and free is not None and (free/total<.10 or free<5))

def evaluate(name,item):
    if item is None: return ('Aguardando','Execute o diagnóstico.','')
    if not item['ok']: return ('Indisponível','Não foi possível consultar este módulo.','Tente executar como administrador. Isso não comprova defeito.')
    v=item['value']
    if name=='Hardware':
        return ('OK','Informações básicas identificadas.','A identificação não testa a integridade física.')
    if name=='Componentes':
        missing=[k for k in ['Processadores','Memorias','PlacasDeVideo','PlacasMae','Discos'] if not rows((v or {}).get(k))]
        return ('Indisponível' if missing else 'OK','Inventário parcial: '+', '.join(missing) if missing else 'Componentes identificados.','Fabricantes e modelos dependem dos dados do firmware e dos drivers.')
    if name=='Armazenamento':
        if not isinstance(v,dict):return ('Indisponível','Não foi possível verificar os discos.','Execute como administrador.')
        disks=rows(v.get('Discos')); critical=[]; warn=[]; unknown=[]; checked=0
        for d in disks:
            model=d.get('Modelo') or 'Disco'
            sm=d.get('SMART') or {}
            st=sm.get('EstadoSMART')
            state=str(d.get('Estado') or '').lower()
            wear=number(sm.get('DesgastePercentual') if sm.get('DesgastePercentual') is not None else d.get('DesgastePercentual'))
            read=number(d.get('ErrosLeituraNaoCorrigidos')); write=number(d.get('ErrosGravacaoNaoCorrigidos'))
            temp=number(sm.get('Temperatura') if sm.get('Temperatura') is not None else d.get('Temperatura'))
            native_ok=state=='healthy' and not d.get('Limitacao') and temp is not None and temp>0 and all(x is not None for x in [read,write]) and (str(d.get('Tipo')).upper()!='SSD' or wear is not None)
            if state=='unhealthy' or st=='Crítico' or (wear is not None and wear>=100):critical.append(model)
            elif state=='warning' or st=='Atenção' or (wear is not None and wear>=90) or any(x is not None and x>0 for x in [read,write]) or (temp is not None and temp>=70):warn.append(model)
            if st=='OK' or native_ok:checked+=1
            elif st not in ('Crítico','Atenção'):unknown.append(model)
        for sm in rows((v.get('SMART') or {}).get('Discos')):
            if any(d.get('SMART') is sm or (d.get('SMART') and d['SMART'].get('Dispositivo')==sm.get('Dispositivo')) for d in disks):continue
            label=sm.get('Modelo') or sm.get('Dispositivo') or 'Disco SMART'
            if sm.get('EstadoSMART')=='Crítico':critical.append(label)
            elif sm.get('EstadoSMART')=='Atenção':warn.append(label)
        low=[str(d.get('DeviceID') or 'Unidade') for d in rows(v.get('Volumes')) if low_space(d)]
        incomplete=' Alguns discos ainda não foram verificados integralmente.' if unknown or not disks else ''
        if critical:return ('Crítico','Alerta grave no disco: '+', '.join(critical)+'.'+incomplete,'Faça backup e procure avaliação técnica.')
        if warn:return ('Atenção','Alerta de saúde: '+', '.join(warn)+'.'+incomplete,'Faça backup e verifique o disco.')
        if low:return ('Atenção','Pouco espaço livre em '+', '.join(low)+'.'+incomplete,'Libere espaço com segurança; isso não indica defeito físico.')
        if not disks or unknown:return ('Indisponível','Não foi possível confirmar a saúde de todos os discos.','Execute como administrador e verifique os detalhes SMART.')
        return ('OK',f'{checked} disco(s) sem alerta nos indicadores consultados.','Mantenha backups; SMART não garante ausência de falhas.')
    if not isinstance(v,list): return ('Indisponível','Não foi possível verificar os registros.','Repita a consulta.')
    events=rows(v)
    if name=='Desligamentos':
        kernel=sum(str(e.get('Id'))=='41' for e in events)
        improper=sum(str(e.get('Id'))=='6008' for e in events)
        blue=sum(str(e.get('Id'))=='1001' for e in events)
        normal=sum(str(e.get('Id'))=='1074' for e in events)
        if kernel or improper or blue:
            msg=f'{kernel} reinicializações após desligamento incorreto; {improper} registros adicionais de desligamento incorreto; {blue} falhas do sistema.'
            return ('Atenção',msg,'Verifique se o PC desliga sozinho, trava ou reinicia. Se repetir, teste alimentação, temperatura e memória.')
        return ('OK',f'Nenhum desligamento inesperado encontrado; {normal} desligamentos solicitados.','Nenhuma ação urgente por este histórico.')
    if name=='Erros de disco':
        severe=[e for e in events if str(e.get('Id'))=='7' and str(e.get('ProviderName','')).lower()=='disk']
        return ('Crítico' if severe else 'Atenção' if events else 'OK',f'{len(events)} registros de armazenamento encontrados.'+(' Há registros de bloco defeituoso.' if severe else ''),'Faça backup e investigue o armazenamento.' if events else 'Nenhum alerta de armazenamento nos registros consultados.')
    severe=[e for e in events if str(e.get('Level'))=='1' or ('whea' in str(e.get('ProviderName','')).lower() and str(e.get('Level'))=='2')]
    errors=[e for e in events if str(e.get('Level')) in ('1','2')]
    return ('Atenção' if errors else 'OK',f'{len(errors)} erros ou eventos críticos e {len(events)-len(errors)} avisos.'+(' Limite de 300 registros atingido.' if len(events)>=300 else ''),'Investigue eventos recorrentes ou recentes; um evento isolado não comprova defeito.' if events else 'Nenhum aviso ou erro encontrado na consulta.')
def conclusion(data):
    results=[evaluate(k,data.get(k)) for k in SCRIPTS]
    states=[r[0] for r in results]
    status=next((x for x in ['Crítico','Atenção','Indisponível','Aguardando'] if x in states),'OK')
    title={'Crítico':'Problema importante detectado','Atenção':'Atenção necessária','Indisponível':'Diagnóstico incompleto','Aguardando':'Aguardando diagnóstico','OK':'Nenhum alerta encontrado'}[status]
    if 'Indisponível' in states and status in ('Crítico','Atenção'): title+=' — dados incompletos'
    return status,title
def inventory(v):
    output=[]
    for group,items in (v or {}).items():
        output.append(group.upper())
        for i,device in enumerate(rows(items),1):
            output.append(f'  Componente {i}')
            for k,val in device.items():
                clean=str(val).strip() if val is not None else ''
                output.append('    '+LABELS.get(k,k)+': '+(clean or 'Não informado'))
        if not rows(items):output.append('  Não identificado')
        output.append('')
    return '\n'.join(output)

VERSION='0.5'
CHECKS=('Armazenamento','Desligamentos','Erros do Windows','Erros de disco')
NAMES={'Processadores':'PROCESSADOR','Memorias':'MEMÓRIA RAM','PlacasDeVideo':'PLACA DE VÍDEO','PlacasMae':'PLACA-MÃE','Discos':'HD / SSD'}
def clean(v):
    s=str(v).strip() if v is not None else ''
    if s.lower() in ('','0000','0','unknown','none','n/a','to be filled by o.e.m.','default string','system product name','system manufacturer','(standard disk drives)','unspecified'):
        return 'Não informado'
    return {'GenuineIntel':'Intel','AuthenticAMD':'AMD'}.get(s,s)
def metric(v,unit=''):
    return ('Não informado' if v is None or v=='' else str(v)+(' '+unit if unit else ''))
def card_data(k,d):
    if k=='Processadores': return clean(d.get('Name')),[('Fabricante',clean(d.get('Manufacturer'))),('Núcleos',metric(d.get('NumberOfCores'))),('Threads',metric(d.get('NumberOfLogicalProcessors')))]
    if k=='Memorias': return metric(d.get('Capacidade_GB'),'GiB')+' de RAM',[('Fabricante',clean(d.get('Manufacturer'))),('Modelo',clean(d.get('PartNumber'))),('Slot',clean(d.get('DeviceLocator'))),('Velocidade',metric(d.get('ConfiguredClockSpeed') or d.get('Speed'),'MHz'))]
    if k=='PlacasDeVideo':return clean(d.get('Name')),[('Fabricante informado',clean(d.get('AdapterCompatibility'))),('Driver',clean(d.get('DriverVersion')))]
    if k=='PlacasMae':return clean(d.get('Product')),[('Fabricante',clean(d.get('Manufacturer'))),('Versão',clean(d.get('Version')))]
    return clean(d.get('Model')),[('Fabricante informado',clean(d.get('Manufacturer'))),('Capacidade',metric(d.get('Capacidade_GB'),'GiB')),('Interface',clean(d.get('InterfaceType')))]
def summary(data,busy=False):
    if busy:return 'Aguardando','Analisando seu computador','A coleta está em andamento.',''
    if not data:return 'Aguardando','Pronto para diagnosticar','Verifique a saúde dos discos e os registros de falhas.','Clique em Executar diagnóstico.'
    rs=[(k,evaluate(k,data.get(k))) for k in CHECKS]
    alerts=[(k,a) for k,a in rs if a[0] in ('Crítico','Atenção')]
    incomplete=any(a[0] in ('Indisponível','Aguardando') or 'não foram verificados integralmente' in a[1] for k,a in rs)
    if alerts:
        critical=any(a[0]=='Crítico' for k,a in alerts)
        worst=next((a for k,a in alerts if a[0]=='Crítico'),alerts[0][1])
        why='; '.join(k for k,a in alerts)+' precisam de verificação.'
        if incomplete:why+=' Algumas consultas ficaram incompletas.'
        return ('Crítico' if critical else 'Atenção','Ação prioritária necessária' if critical else 'Seu PC precisa de atenção',why,worst[2])
    if incomplete:return 'Indisponível','Diagnóstico incompleto','Não foi possível verificar todos os indicadores.','Repita como administrador ou use testes complementares.'
    return 'OK','Nenhum alerta relevante encontrado','Os indicadores consultados não apontaram problemas prioritários.','Mantenha backups; esta triagem não substitui testes físicos.'
def display_status(s):
    return {'Indisponível':'Não verificado','Aguardando':'Aguardando','OK':'Sem alerta','Atenção':'Atenção','Crítico':'Crítico'}.get(s,s)
def event_title(name,e):
    n=str(e.get('Id')); p=str(e.get('ProviderName','')).lower()
    if name=='Desligamentos':return {'41':'Reinicialização após desligamento incorreto','6008':'Desligamento incorreto','1074':'Desligamento solicitado','1001':'Falha do sistema'}.get(n,'Evento de energia')
    if name=='Erros de disco':
        if p=='disk':return {'7':'Bloco defeituoso registrado','11':'Erro de controlador','51':'Erro durante operação de disco','153':'Operação de disco repetida','157':'Disco removido inesperadamente'}.get(n,'Erro ou aviso de disco')
        if 'ntfs' in p and n=='55':return 'Possível corrupção do sistema de arquivos'
        if n=='129':return 'Reinicialização do dispositivo de armazenamento'
        return 'Evento de armazenamento'
    if 'whea' in p:return 'Evento de hardware registrado'
    return 'Erro do sistema' if str(e.get('Level')) in ('1','2') else 'Aviso do sistema'

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('PC Doctor v'+VERSION+' | Advanced Diagnostics')
        self.geometry('1120x740');self.minsize(900,600);self.configure(bg=BG)
        self.data={};self.q=queue.Queue();self.busy=False;self.days=tk.StringVar(value='30');self.current='Visão geral';self.period=30;self.started=''
        side=tk.Frame(self,bg=PANEL,width=208);side.pack(side='left',fill='y');side.pack_propagate(False)
        tk.Label(side,text='PC DOCTOR',font=('Segoe UI',20,'bold'),fg=BLUE,bg=PANEL).pack(pady=(28,2))
        tk.Label(side,text='ADVANCED DIAGNOSTICS',fg=MUTED,bg=PANEL,font=('Segoe UI',9)).pack(pady=(0,25))
        self.nav={}
        for n in ('Visão geral','Componentes','Hardware','Armazenamento','Desligamentos','Erros do Windows','Erros de disco'):
            b=tk.Button(side,text=n,anchor='w',padx=16,pady=11,bg=PANEL,fg=TEXT,activebackground='#233346',activeforeground=BLUE,bd=0,font=('Segoe UI',11),command=lambda name=n:self.show(name),cursor='hand2')
            b.pack(fill='x',padx=7,pady=2);self.nav[n]=b
        tk.Label(side,text='v'+VERSION+' | Somente leitura',bg=PANEL,fg=MUTED).pack(side='bottom',pady=20)
        main=tk.Frame(self,bg=BG);main.pack(side='left',fill='both',expand=True,padx=20,pady=18)
        bar=tk.Frame(main,bg=BG);bar.pack(fill='x')
        self.heading=tk.Label(bar,text='',bg=BG,fg=TEXT,font=('Segoe UI',23,'bold'));self.heading.pack(side='left')
        self.button(bar,'Relatório técnico',self.export).pack(side='right',padx=(7,0))
        self.button(bar,'Detalhes técnicos',self.details).pack(side='right')
        ctr=tk.Frame(main,bg=BG);ctr.pack(fill='x',pady=(12,4))
        tk.Label(ctr,text='Histórico (dias):',bg=BG,fg=MUTED).pack(side='left')
        self.combo=ttk.Combobox(ctr,textvariable=self.days,values=['7','15','30','90'],state='readonly',width=5);self.combo.pack(side='left',padx=8)
        self.scan=self.button(ctr,'Executar diagnóstico',self.start,True);self.scan.pack(side='right')
        self.button(ctr,'Relatório para cliente',self.export_client).pack(side='right',padx=(0,8))
        self.status=tk.Label(main,text='Pronto para diagnosticar.',bg=BG,fg=MUTED,anchor='w');self.status.pack(fill='x',pady=(4,8))
        wrap=tk.Frame(main,bg=BG);wrap.pack(fill='both',expand=True)
        self.canvas=tk.Canvas(wrap,bg=BG,bd=0,highlightthickness=0)
        scroll=ttk.Scrollbar(wrap,orient='vertical',command=self.canvas.yview);scroll.pack(side='right',fill='y')
        self.canvas.pack(side='left',fill='both',expand=True);self.canvas.configure(yscrollcommand=scroll.set)
        self.page=tk.Frame(self.canvas,bg=BG);self.win=self.canvas.create_window((0,0),window=self.page,anchor='nw')
        self.canvas.bind('<Configure>',self.resize);self.page.bind('<Configure>',lambda e:self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.bind_all('<MouseWheel>',self.wheel)
        self.show(self.current);self.after(100,self.poll)
    def button(self,parent,text,cmd,primary=False):
        return tk.Button(parent,text=text,command=cmd,bg=BLUE if primary else PANEL,fg=BG if primary else TEXT,bd=0,padx=12,pady=8,font=('Segoe UI',10,'bold'),cursor='hand2')
    def resize(self,e):
        self.canvas.itemconfigure(self.win,width=e.width)
        def update(w):
            if hasattr(w,'ratio'):w.config(wraplength=max(150,int(e.width*w.ratio)-38))
            for c in w.winfo_children():update(c)
        update(self.page)
    def wheel(self,e):
        if not isinstance(e.widget,tk.Text):self.canvas.yview_scroll(-int(e.delta/120),'units')
    def label(self,p,t,size=11,color=TEXT,bold=False,ratio=1,bg=PANEL):
        l=tk.Label(p,text=t,bg=bg,fg=color,font=('Segoe UI',size,'bold' if bold else 'normal'),anchor='w',justify='left',wraplength=max(150,int(max(self.canvas.winfo_width(),640)*ratio)-38))
        l.ratio=ratio;l.pack(fill='x',pady=2);return l
    def panel(self,p):
        return tk.Frame(p,bg=PANEL,highlightthickness=1,highlightbackground='#283446',padx=13,pady=10)
    def hero(self,state,title,why,action):
        f=self.panel(self.page);f.pack(fill='x',pady=(0,9))
        self.label(f,display_status(state).upper(),10,COLORS[state],True)
        self.label(f,title,21,COLORS[state],True)
        self.label(f,why,11)
        if action:self.label(f,'O que fazer: '+action,11,TEXT,True)
    def card(self,title,main,fields):
        f=self.panel(self.page);f.pack(fill='x',pady=4)
        self.label(f,title,10,BLUE,True);self.label(f,main,16,TEXT,True)
        for k,v in fields:self.label(f,k+': '+str(v),11,MUTED)
        return f
    def show(self,name):
        self.current=name;self.heading.config(text=name)
        for key,b in self.nav.items():b.config(bg='#233346' if key==name else PANEL,fg=BLUE if key==name else TEXT)
        for w in self.page.winfo_children():w.destroy()
        self.canvas.yview_moveto(0)
        if name=='Visão geral':
            self.hero(*summary(self.data,self.busy))
            grid=tk.Frame(self.page,bg=BG);grid.pack(fill='x')
            for i,key in enumerate(CHECKS):
                state,msg,advice=evaluate(key,self.data.get(key))
                f=self.panel(grid);f.grid(row=i//2,column=i%2,sticky='nsew',padx=4,pady=4)
                self.label(f,key,11,TEXT,True,.5);self.label(f,display_status(state),17,COLORS[state],True,.5)
                self.label(f,msg,10,MUTED,False,.5)
                self.button(f,'Ver detalhes',lambda n=key:self.show(n)).pack(anchor='w',pady=(5,0))
            for i in range(2):grid.columnconfigure(i,weight=1,uniform='check')
            self.label(self.page,'Triagem inicial • Os registros consultados não substituem testes físicos.',10,MUTED,bg=BG)
            return
        item=self.data.get(name);state,msg,advice=evaluate(name,item)
        self.hero(state,('Inventário de peças' if name=='Componentes' else 'Resultado da verificação'),msg,advice)
        if not item or not item['ok']:return
        v=item['value']
        if name=='Componentes':
            for k,group in NAMES.items():
                devices=rows((v or {}).get(k))
                if not devices:self.card(group,'Não identificado',[])
                for i,d in enumerate(devices,1):
                    main,fields=card_data(k,d);self.card(group+(' '+str(i) if len(devices)>1 else ''),main,fields)
        elif name=='Hardware':
            self.card('SISTEMA OPERACIONAL',clean(v.get('Windows')),[('Computador',clean(v.get('Computador'))),('Última inicialização',clean(v.get('UltimaInicializacao')))])
            f=self.card('MEMÓRIA RAM',metric(v.get('RAM_GB'),'GiB')+' instalados',[('Disponível',metric(v.get('RAM_Livre_GB'),'GiB'))])
            total=number(v.get('RAM_GB'));free=number(v.get('RAM_Livre_GB'))
            if total and free is not None:self.meter(f,(total-free)/total*100,'Memória em uso')
            self.card('PROCESSADOR',clean(v.get('CPU')),[])
            self.card('PLACA-MÃE',clean(v.get('PlacaMae')),[('BIOS',clean(v.get('BIOS')))])
            self.button(self.page,'Ver marcas e modelos',lambda:self.show('Componentes')).pack(anchor='w',pady=5)
        elif name=='Armazenamento':
            for i,d in enumerate(rows(v.get('Discos')),1):
                st,why,act=evaluate(name,{'ok':True,'value':{'Discos':[d]}})
                sm=d.get('SMART') or {}
                temp=sm.get('Temperatura') if sm.get('Temperatura') is not None else d.get('Temperatura')
                hours=sm.get('HorasLigado') if sm.get('HorasLigado') is not None else d.get('HorasLigado')
                f=self.card('DISCO '+str(i)+' • '+clean(d.get('Tipo')),clean(d.get('Modelo')),[('Capacidade',metric(d.get('Capacidade_GB'),'GiB')),('Interface',clean(d.get('Barramento'))),('Temperatura',metric(temp,'°C') if (number(temp) or 0)>0 else 'Não informado'),('Horas de uso',metric(hours,'h'))])
                self.label(f,display_status(st)+' — '+why,12,COLORS[st],True)
                if sm:self.smart_fields(f,sm)
                else:self.label(f,'SMART não associado automaticamente a este disco. Confira os resultados abaixo.',10,MUTED)
                self.label(f,act,11)
            for d in rows((v.get('SMART') or {}).get('Discos')):
                if any(x.get('SMART') and x['SMART'].get('Dispositivo')==d.get('Dispositivo') for x in rows(v.get('Discos'))):continue
                f=self.card('LEITURA SMART DIRETA',clean(d.get('Modelo') or d.get('Dispositivo')),[])
                self.smart_fields(f,d)
                self.label(f,'Disco identificado pela ferramenta SMART; vínculo com o inventário do Windows não confirmado.',10,MUTED)
            if not rows((v.get('SMART') or {}).get('Discos')):
                self.card('SMART','Leitura não disponível',[('Como resolver','Execute como administrador. Se persistir, verifique o controlador ou a ferramenta do fabricante.')])
            for d in rows(v.get('Volumes')):
                low=low_space(d)
                f=self.card('UNIDADE '+clean(d.get('DeviceID')),metric(d.get('Livre_GB'),'GiB')+' livres',[('Capacidade',metric(d.get('Total_GB'),'GiB'))])
                total=number(d.get('Total_GB'));free=number(d.get('Livre_GB'))
                if total and free is not None:self.meter(f,(total-free)/total*100,'Espaço utilizado')
                if low:self.label(f,'ATENÇÃO — pouco espaço livre. Libere arquivos com segurança.',11,COLORS['Atenção'],True)
        else:
            groups={}
            for e in rows(v):
                key=(event_title(name,e),str(e.get('Id')),str(e.get('ProviderName')))
                groups.setdefault(key,[]).append(e)
            if name=='Desligamentos':
                self.label(self.page,'Os códigos 41 e 6008 podem se referir ao mesmo desligamento. A causa precisa de investigação.',10,MUTED,bg=BG)
            for (title,code,p),ev in sorted(groups.items(),key=lambda k:-len(k[1]))[:25]:
                self.card(title,str(len(ev))+' registro(s)',[('Mais recente',clean(ev[0].get('Data'))),('Código',code)])
            if len(groups)>25:self.label(self.page,'Mais registros disponíveis nos detalhes técnicos.',10,MUTED,bg=BG)
    def smart_fields(self,f,sm):
        st=sm.get('EstadoSMART','Indisponível')
        self.label(f,'SMART: '+display_status(st),16,COLORS[st],True)
        if sm.get('SMART_Aprovado') is not None:
            self.label(f,'Autodiagnóstico informado pelo disco: '+('aprovado' if sm['SMART_Aprovado'] else 'reprovado'),11)
        if sm.get('LeituraParcial'):self.label(f,'Alguns comandos SMART não foram concluídos.',10,MUTED)
        life=sm.get('VidaRestante')
        if life is not None:
            self.label(f,str(life)+'% de vida útil estimada',20,BLUE,True)
            self.meter(f,life,'Vida restante estimada pelo desgaste')
        else:self.label(f,'Vida útil estimada: não informada pelo disco.',11,MUTED)
        for key,label,unit in [('Temperatura','Temperatura','°C'),('HorasLigado','Horas de funcionamento','h'),('Ciclos','Vezes ligado',''),('Realocados','Setores realocados',''),('Pendentes','Setores pendentes',''),('Incorrigiveis','Setores incorrigíveis',''),('ErrosMidiaNVMe','Erros de mídia NVMe','')]:
            if sm.get(key) is not None:self.label(f,label+': '+metric(sm[key],unit),11,MUTED)
        if st in ('Crítico','Atenção'):self.label(f,'Recomendação: faça backup e investigue o alerta.',11,COLORS[st],True)
        elif st=='OK':self.label(f,'Nenhum alerta nos dados SMART disponíveis. Não é um teste completo de superfície.',10,MUTED)
    def meter(self,f,pct,title):
        pct=max(0,min(100,pct))
        self.label(f,title+': '+str(round(pct))+'%',10,MUTED)
        ttk.Progressbar(f,maximum=100,value=pct).pack(fill='x',pady=4)
    def start(self):
        if self.busy:return
        self.busy=True;self.data={};self.period=int(self.days.get());self.started=datetime.datetime.now().isoformat(timespec='seconds')
        self.scan.config(state='disabled');self.combo.config(state='disabled');self.show('Visão geral')
        def worker():
            for i,(name,script) in enumerate(SCRIPTS.items(),1):
                self.q.put(('status',f'Verificando {name} ({i}/{len(SCRIPTS)})...'))
                try:
                    value=ps(script.replace('DAYS',str(self.period)))
                    if name=='Armazenamento':
                        self.q.put(('status','Consultando SMART diretamente nos discos...'))
                        value=smart_probe.attach(value,smart_probe.collect())
                    item={'ok':True,'value':value}
                except Exception as e:item={'ok':False,'value':str(e)}
                self.q.put(('data',name,item))
            self.q.put(('done',))
        threading.Thread(target=worker,daemon=True).start()
    def poll(self):
        try:
            while True:
                m=self.q.get_nowait()
                if m[0]=='status':self.status.config(text=m[1])
                elif m[0]=='data':self.data[m[1]]=m[2];self.show(self.current)
                else:
                    self.busy=False;self.scan.config(state='normal');self.combo.config(state='readonly')
                    self.status.config(text='Diagnóstico concluído • histórico de '+str(self.period)+' dias');self.show(self.current)
        except queue.Empty:pass
        self.after(100,self.poll)
    def details(self):
        if not self.data:messagebox.showinfo('PC Doctor','Execute um diagnóstico primeiro.');return
        w=tk.Toplevel(self);w.title('PC Doctor • Detalhes técnicos');w.geometry('850x600')
        scroll=ttk.Scrollbar(w);scroll.pack(side='right',fill='y')
        t=tk.Text(w,bg=PANEL,fg=TEXT,font=('Consolas',11),wrap='word',yscrollcommand=scroll.set);t.pack(fill='both',expand=True)
        scroll.config(command=t.yview)
        selected=self.data if self.current=='Visão geral' else {self.current:self.data.get(self.current)}
        t.insert('1.0',pretty(selected));t.config(state='disabled')
    def export_client(self):
        if self.busy or not self.data:
            messagebox.showinfo('PC Doctor','Conclua o diagnóstico antes de gerar o relatório para o cliente.')
            return
        dlg=tk.Toplevel(self);dlg.title('Relatório para cliente');dlg.configure(bg=BG);dlg.resizable(False,False)
        dlg.transient(self);dlg.grab_set()
        panel=tk.Frame(dlg,bg=BG,padx=22,pady=18);panel.pack(fill='both',expand=True)
        tk.Label(panel,text='Relatório de atendimento',bg=BG,fg=TEXT,font=('Segoe UI',17,'bold')).pack(anchor='w')
        tk.Label(panel,text='Preencha os dados opcionais ou gere o relatório sem identificação.',bg=BG,fg=MUTED,font=('Segoe UI',10),wraplength=400,justify='left').pack(anchor='w',pady=(3,14))
        fields=[]
        for label in ('Nome do cliente','Responsável técnico','Nº do atendimento'):
            tk.Label(panel,text=label,bg=BG,fg=TEXT,anchor='w').pack(fill='x',pady=(6,3))
            entry=tk.Entry(panel,bg=PANEL,fg=TEXT,insertbackground=TEXT,relief='flat',font=('Segoe UI',11))
            entry.pack(fill='x',ipady=6);fields.append(entry)
        tk.Label(panel,text='Sem números de série, nomes do computador ou registros técnicos brutos.',bg=BG,fg=MUTED,wraplength=400,justify='left').pack(anchor='w',pady=12)
        controls=tk.Frame(panel,bg=BG);controls.pack(fill='x')
        def save():
            path=filedialog.asksaveasfilename(parent=dlg,title='Salvar relatório para cliente',initialfile='PCDoctor-Relatorio-Cliente.html',defaultextension='.html',filetypes=[('Relatório HTML','*.html')])
            if not path:return
            try:
                from pathlib import Path
                doc=client_report.build_report(self.data,evaluate,summary,self.started,self.period,*(e.get() for e in fields))
                target=Path(path).resolve()
                target.write_text(doc,encoding='utf-8')
            except (OSError,ValueError) as exc:
                messagebox.showerror('PC Doctor','Não foi possível salvar o relatório: '+str(exc),parent=dlg)
                return
            dlg.destroy()
            try:
                opened=webbrowser.open(target.as_uri())
            except Exception:
                opened=False
            messagebox.showinfo('PC Doctor','Relatório para cliente salvo.'+(' Use Imprimir / Salvar PDF no navegador.' if opened else ' Abra o arquivo HTML salvo no navegador para imprimir ou salvar em PDF.'),parent=self)
        self.button(controls,'Gerar relatório',save,True).pack(side='right')
        self.button(controls,'Cancelar',dlg.destroy).pack(side='right',padx=8)
        fields[0].focus_set()
        dlg.bind('<Escape>',lambda e:dlg.destroy())
    def export(self):
        if self.busy or not self.data:messagebox.showinfo('PC Doctor','Conclua o diagnóstico primeiro.');return
        path=filedialog.asksaveasfilename(defaultextension='.html',filetypes=[('Relatório HTML','*.html')])
        if not path:return
        esc=html.escape
        state,title,why,act=summary(self.data)
        doc='<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>PC Doctor</title><style>body{background:#090c12;color:#edf3fa;font:16px Segoe UI,sans-serif;max-width:900px;margin:30px auto;padding:20px}section,pre{background:#151b25;padding:15px;border-radius:8px}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style><h1>PC Doctor v'+VERSION+'</h1><p>'+esc(self.started)+' | Histórico: '+str(self.period)+' dias</p><section><h2>'+esc(title)+'</h2><p>'+esc(why)+'</p><b>'+esc(act)+'</b></section>'
        for k in SCRIPTS:
            st,msg,advice=evaluate(k,self.data.get(k))
            doc+='<h2>'+esc(k)+' — '+esc(display_status(st))+'</h2><p>'+esc(msg)+' '+esc(advice)+'</p>'
            doc+='<details><summary>Dados técnicos</summary><pre>'+esc(pretty(self.data.get(k)))+'</pre></details>'
        try:
            with open(path,'w',encoding='utf-8') as f:f.write(doc+'</html>')
            messagebox.showinfo('PC Doctor','Relatório salvo.')
        except OSError as e:messagebox.showerror('PC Doctor',str(e))

def self_test():
    import ast
    from pathlib import Path
    tree=ast.parse(Path(__file__).read_text(encoding='utf-8'))
    assert sum(isinstance(n,ast.ClassDef) and n.name=='App' for n in tree.body)==1
    assert set(SCRIPTS)=={'Hardware','Componentes','Armazenamento','Desligamentos','Erros do Windows','Erros de disco'}
    assert evaluate('Erros de disco',{'ok':False,'value':'falha'})[0]=='Indisponível'
    assert evaluate('Erros de disco',{'ok':True,'value':[{'Id':7,'ProviderName':'disk'}]})[0]=='Crítico'
    assert evaluate('Desligamentos',{'ok':True,'value':[{'Id':1074}]})[0]=='OK'
    assert evaluate('Desligamentos',{'ok':True,'value':[{'Id':41}]})[0]=='Atenção'
    assert evaluate('Armazenamento',{'ok':True,'value':{'Discos':[{'Estado':'Healthy'}]}})[0]=='Indisponível'
    smart_probe.self_test()
    client_report.self_test()
    assert low_space({'Total_GB':223.57,'Livre_GB':17.75})
    assert evaluate('Armazenamento',{'ok':True,'value':{'Discos':[{'Estado':'Healthy','SMART':{'EstadoSMART':'OK'}}]}})[0]=='OK'
    assert clean('0000')=='Não informado'
    assert summary({},True)[0]=='Aguardando'
    if platform.system()=='Windows':
        for name,script in SCRIPTS.items():
            encoded=base64.b64encode(script.replace('DAYS','30').encode('utf-16-le')).decode('ascii')
            check="$s=[Text.Encoding]::Unicode.GetString([Convert]::FromBase64String('"+encoded+"')); $t=$null; $e=$null; [void][System.Management.Automation.Language.Parser]::ParseInput($s,[ref]$t,[ref]$e); if($e.Count){$e | Out-String | Write-Error; exit 1}"
            p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',check],capture_output=True,text=True,timeout=30)
            assert p.returncode==0,(name,p.stderr)
    print('Self-test OK')

if __name__=='__main__':
    if '--self-test' in sys.argv:self_test()
    else:App().mainloop()
