import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import subprocess, json, threading, queue, platform, datetime, shutil, os, html

BG='#090c12'; PANEL='#151b25'; TEXT='#e5edf6'; MUTED='#9aaabd'; BLUE='#39bdf8'

def ps(script):
    if platform.system()!='Windows': raise RuntimeError('Consulta disponivel somente no Windows.')
    p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command', '[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; $ErrorActionPreference="Stop"; '+script],capture_output=True,encoding='utf-8',errors='replace',timeout=70,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if p.returncode: raise RuntimeError(p.stderr.strip() or 'Falha na consulta')
    return json.loads(p.stdout.strip() or 'null')

SCRIPTS={
'Hardware': r'''$c=Get-CimInstance Win32_ComputerSystem; $o=Get-CimInstance Win32_OperatingSystem; $p=Get-CimInstance Win32_Processor; $b=Get-CimInstance Win32_BaseBoard; [pscustomobject]@{Computador=$c.Name; Fabricante=$c.Manufacturer; Modelo=$c.Model; Windows=$o.Caption; CPU=($p.Name -join '; '); RAM_GB=[math]::Round($c.TotalPhysicalMemory/1GB,2); RAM_Livre_GB=[math]::Round($o.FreePhysicalMemory/1MB,2); PlacaMae=($b.Product -join '; '); BIOS=(Get-CimInstance Win32_BIOS).SMBIOSBIOSVersion; UltimaInicializacao=$o.LastBootUpTime.ToString('yyyy-MM-dd HH:mm:ss')} | ConvertTo-Json -Depth 4''',
'Armazenamento': r'''$d=@(Get-PhysicalDisk | ForEach-Object { $disk=$_; $r=$null; $err=$null; try {$r=$disk | Get-StorageReliabilityCounter -ErrorAction Stop} catch {$err=$_.Exception.Message}; [pscustomobject]@{Modelo=$disk.FriendlyName; Tipo=[string]$disk.MediaType; Barramento=[string]$disk.BusType; Capacidade_GB=[math]::Round($disk.Size/1GB,2); Estado=[string]$disk.HealthStatus; Operacao=($disk.OperationalStatus -join ', '); Temperatura=$r.Temperature; DesgastePercentual=$r.Wear; HorasLigado=$r.PowerOnHours; ErrosLeituraNaoCorrigidos=$r.ReadErrorsUncorrected; ErrosGravacaoNaoCorrigidos=$r.WriteErrorsUncorrected; Limitacao=$err} }); $v=@(Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' | Select-Object DeviceID,VolumeName,@{n='Total_GB';e={[math]::Round($_.Size/1GB,2)}},@{n='Livre_GB';e={[math]::Round($_.FreeSpace/1GB,2)}}); [pscustomobject]@{Discos=$d; Volumes=$v} | ConvertTo-Json -Depth 6''',
'Desligamentos': r'''$h=@{LogName='System';StartTime=(Get-Date).AddDays(-DAYS);Id=41,6008,1074,1001}; try {$e=@(Get-WinEvent -FilterHashtable $h -MaxEvents 300 -ErrorAction Stop | Where-Object {($_.Id -eq 41 -and $_.ProviderName -eq 'Microsoft-Windows-Kernel-Power') -or ($_.Id -eq 6008 -and $_.ProviderName -eq 'EventLog') -or ($_.Id -eq 1074 -and $_.ProviderName -eq 'User32') -or ($_.Id -eq 1001 -and $_.ProviderName -match 'WER-SystemErrorReporting|BugCheck')} | Select-Object @{n='Data';e={$_.TimeCreated.ToString('yyyy-MM-dd HH:mm:ss')}},Id,ProviderName,Message)} catch {if($_.FullyQualifiedErrorId -like 'NoMatchingEventsFound*'){$e=@()}else{throw}}; ConvertTo-Json -InputObject $e -Depth 4''',
'Erros do Windows': r'''$h=@{LogName='System';StartTime=(Get-Date).AddDays(-DAYS);Level=1,2,3}; try {$e=@(Get-WinEvent -FilterHashtable $h -MaxEvents 300 -ErrorAction Stop | Select-Object @{n='Data';e={$_.TimeCreated.ToString('yyyy-MM-dd HH:mm:ss')}},Id,ProviderName,LevelDisplayName,Level,Message)} catch {if($_.FullyQualifiedErrorId -like 'NoMatchingEventsFound*'){$e=@()}else{throw}}; ConvertTo-Json -InputObject $e -Depth 4''',
'Erros de disco': r'''$h=@{LogName='System';StartTime=(Get-Date).AddDays(-DAYS);Level=1,2,3}; $e=@(); try {$e=@(Get-WinEvent -FilterHashtable $h -ErrorAction Stop | Where-Object {$_.ProviderName -match '^(disk|Ntfs|Microsoft-Windows-Ntfs|storahci|stornvme|storport|Microsoft-Windows-StorPort|iaStor.*|volmgr)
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
        disks=rows((v or {}).get('Discos')); critical=[]; warn=[]; unknown=[]
        for d in disks:
            model=d.get('Modelo') or 'Disco'
            state=str(d.get('Estado') or '').lower()
            wear=number(d.get('DesgastePercentual')); read=number(d.get('ErrosLeituraNaoCorrigidos')); write=number(d.get('ErrosGravacaoNaoCorrigidos')); temp=number(d.get('Temperatura'))
            if state=='unhealthy' or (wear is not None and wear>=100): critical.append(model)
            elif state=='warning' or (wear is not None and wear>=90) or any(x is not None and x>0 for x in [read,write]) or (temp is not None and temp>=70): warn.append(model)
            if state!='healthy' or d.get('Limitacao') or any(x is None for x in [read,write,temp]) or (str(d.get('Tipo')).upper()=='SSD' and wear is None): unknown.append(model)
        if critical:return ('Crítico','Alerta grave de armazenamento: '+', '.join(critical),'Faça backup e procure avaliação técnica.')
        if warn:return ('Atenção','Indicadores de armazenamento precisam de análise: '+', '.join(warn),'Faça backup e verifique o disco; limites variam por modelo.')
        if not disks or unknown:return ('Indisponível','Saúde detalhada não confirmada para todos os discos.','Use diagnóstico do fabricante ou SMART complementar.')
        return ('OK','Sem alertas nos indicadores disponíveis de '+str(len(disks))+' disco(s).','Isso não garante ausência de falhas.')
    events=rows(v)
    if name=='Desligamentos':
        unexpected=sum(str(e.get('Id')) in ('41','6008') for e in events); blue=sum(str(e.get('Id'))=='1001' for e in events); normal=sum(str(e.get('Id'))=='1074' for e in events)
        msg=f'{unexpected} registros de desligamento inesperado; {blue} registros de falha do sistema; {normal} desligamentos solicitados.'
        return ('Atenção' if unexpected or blue else 'OK',msg,'Registros 41 e 6008 podem representar a mesma ocorrência; não indicam a causa. Investigue se recorrentes.' if unexpected or blue else 'Nenhum desligamento inesperado encontrado nos registros consultados.')
    if name=='Erros de disco':
        severe=[e for e in events if str(e.get('Id'))=='7' and str(e.get('ProviderName','')).lower()=='disk']
        return ('Crítico' if severe else 'Atenção' if events else 'OK',f'{len(events)} registros de armazenamento encontrados.'+(' Há registros de bloco defeituoso.' if severe else ''),'Faça backup e investigue o armazenamento.' if events else 'Nenhum alerta de armazenamento nos registros consultados.')
    severe=[e for e in events if str(e.get('Level'))=='1' or ('whea' in str(e.get('ProviderName','')).lower() and str(e.get('Level'))=='2')]
    errors=[e for e in events if str(e.get('Level')) in ('1','2')]
    return ('Atenção' if events else 'OK',f'{len(events)} avisos ou erros; {len(errors)} erros/críticos; {len(severe)} registros prioritários.','Investigue eventos recorrentes ou recentes; um evento isolado não comprova defeito.' if events else 'Nenhum aviso ou erro encontrado na consulta.')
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

class App(tk.Tk):
    def __init__(self):
        super().__init__(); self.title('PC Doctor | Advanced Diagnostics'); self.geometry('1100x720'); self.minsize(850,550); self.configure(bg=BG); self.data={}; self.q=queue.Queue(); self.busy=False; self.days=tk.StringVar(value='30'); self.current='Visão geral'; self.detail=False
        side=tk.Frame(self,bg=PANEL,width=220); side.pack(side='left',fill='y'); side.pack_propagate(False)
        tk.Label(side,text='PC DOCTOR',font=('Segoe UI',19,'bold'),fg=BLUE,bg=PANEL).pack(pady=(30,2)); tk.Label(side,text='ADVANCED DIAGNOSTICS',fg=MUTED,bg=PANEL,font=('Segoe UI',9)).pack(pady=(0,28))
        for name in ['Visão geral',*SCRIPTS]:
            tk.Button(side,text=name,anchor='w',padx=18,pady=10,bg=PANEL,fg=TEXT,activebackground='#233346',activeforeground=BLUE,bd=0,font=('Segoe UI',11),command=lambda n=name:self.show(n)).pack(fill='x',padx=8)
        tk.Label(side,text='v0.2 | Somente leitura',bg=PANEL,fg=MUTED).pack(side='bottom',pady=20)
        main=tk.Frame(self,bg=BG); main.pack(side='left',fill='both',expand=True,padx=25,pady=25)
        bar=tk.Frame(main,bg=BG); bar.pack(fill='x'); self.heading=tk.Label(bar,text='',bg=BG,fg=TEXT,font=('Segoe UI',24,'bold')); self.heading.pack(side='left')
        tk.Button(bar,text='Exportar HTML',command=self.export,bg=PANEL,fg=TEXT,bd=0,padx=12,pady=8).pack(side='right',padx=4)
        controls=tk.Frame(main,bg=BG); controls.pack(fill='x',pady=15); tk.Label(controls,text='Período de eventos (dias):',bg=BG,fg=MUTED).pack(side='left'); ttk.Combobox(controls,textvariable=self.days,values=['7','15','30','90'],state='readonly',width=5).pack(side='left',padx=8); self.scan=tk.Button(controls,text='Executar diagnóstico',command=self.start,bg=BLUE,fg=BG,bd=0,padx=15,pady=8,font=('Segoe UI',10,'bold')); self.scan.pack(side='right'); tk.Button(controls,text='Detalhes técnicos',command=self.toggle,bg=PANEL,fg=TEXT,bd=0,padx=10,pady=8).pack(side='right',padx=8)
        self.status=tk.Label(main,text='Pronto para coletar dados reais.',bg=BG,fg=MUTED,anchor='w'); self.status.pack(fill='x',pady=(0,8)); self.cards=tk.Frame(main,bg=BG); self.cards.pack(fill='x'); body=tk.Frame(main,bg=PANEL); body.pack(fill='both',expand=True,pady=(12,0)); scroll=tk.Scrollbar(body); scroll.pack(side='right',fill='y'); self.out=tk.Text(body,bg=PANEL,fg=TEXT,font=('Consolas',11),wrap='word',bd=0,padx=15,pady=15,yscrollcommand=scroll.set); self.out.pack(fill='both',expand=True); scroll.config(command=self.out.yview); self.show(self.current); self.after(100,self.poll)
    def toggle(self):
        self.detail=not self.detail; self.show(self.current)
    def show(self,name):
        self.current=name; self.heading.config(text=name)
        for w in self.cards.winfo_children(): w.destroy()
        if name=='Visão geral':
            state,title=conclusion(self.data)
            tk.Label(self.cards,text=title,bg=BG,fg=COLORS[state],font=('Segoe UI',18,'bold'),wraplength=730,justify='left').grid(row=0,column=0,columnspan=3,sticky='w',pady=8)
            for i,key in enumerate(SCRIPTS):
                st,msg,advice=evaluate(key,self.data.get(key)); f=tk.Frame(self.cards,bg=PANEL); f.grid(row=1+i//3,column=i%3,sticky='ew',padx=4,pady=4); self.cards.columnconfigure(i%3,weight=1)
                tk.Label(f,text=key,bg=PANEL,fg=MUTED,font=('Segoe UI',10)).pack(anchor='w',padx=10,pady=(8,0)); tk.Label(f,text=st,bg=PANEL,fg=COLORS[st],font=('Segoe UI',16,'bold')).pack(anchor='w',padx=10,pady=(0,8))
            s='RESULTADO DO DIAGNÓSTICO INICIAL\n\n'
            for key in SCRIPTS:
                st,msg,advice=evaluate(key,self.data.get(key)); s+=f'{key} — {st}\n{msg}\n{advice}\n\n'
            s+='A análise não substitui testes físicos. Eventos limitados a 300 por consulta; logs podem estar incompletos.'
            if self.detail: s+='\n\nDADOS TÉCNICOS\n'+pretty(self.data)
        else:
            item=self.data.get(name); st,msg,advice=evaluate(name,item)
            tk.Label(self.cards,text=st,bg=BG,fg=COLORS[st],font=('Segoe UI',18,'bold')).pack(anchor='w')
            s=msg+'\n\n'+advice
            if item and item['ok'] and name=='Componentes':s+='\n\n'+inventory(item['value'])
            elif item and item['ok'] and name=='Hardware':s+='\n\n'+pretty(item['value'])
            elif item and item['ok'] and name=='Armazenamento':
                for d in rows((item['value'] or {}).get('Discos')):
                    s+='\n\n'+str(d.get('Modelo') or 'Disco')+' — '+str(d.get('Tipo') or 'Tipo não informado')
                    for k,label in [('Capacidade_GB','Capacidade (GiB)'),('Temperatura','Temperatura (°C)'),('DesgastePercentual','Desgaste informado (%)'),('HorasLigado','Horas de uso')]:s+='\n'+label+': '+pretty(d.get(k))
            elif item and item['ok']:
                for e in rows(item['value']):
                    label={'41':'Desligamento inesperado','6008':'Desligamento incorreto','1074':'Desligamento solicitado','1001':'Registro de falha do sistema'}.get(str(e.get('Id')),'Evento do Windows') if name=='Desligamentos' else ('Evento de armazenamento' if name=='Erros de disco' else 'Aviso ou erro do sistema')
                    s+='\n\n'+str(e.get('Data',''))+' — '+label+' (ID '+str(e.get('Id',''))+')'
            if self.detail and item:s+='\n\nDETALHES TÉCNICOS\n'+pretty(item['value'])
        self.out.config(state='normal'); self.out.delete('1.0','end'); self.out.insert('1.0',s); self.out.config(state='disabled')
    def start(self):
        if self.busy:return
        self.busy=True; self.data={}; self.scan.config(state='disabled'); days=int(self.days.get()); self.period=days; self.started=datetime.datetime.now().isoformat(timespec='seconds'); self.show(self.current)
        def run():
            for name,script in SCRIPTS.items():
                self.q.put(('status',name))
                try: item={'ok':True,'value':ps(script.replace('DAYS',str(days)))}
                except Exception as e: item={'ok':False,'value':str(e)}
                self.q.put(('data',name,item))
            self.q.put(('done',))
        threading.Thread(target=run,daemon=True).start()
    def poll(self):
        try:
            while True:
                msg=self.q.get_nowait()
                if msg[0]=='status': self.status.config(text='Consultando: '+msg[1])
                elif msg[0]=='data': self.data[msg[1]]=msg[2]; self.show(self.current)
                else: self.busy=False; self.show(self.current); self.scan.config(state='normal'); self.status.config(text='Coleta concluída. Consulte os módulos e eventuais limitações.')
        except queue.Empty: pass
        self.after(100,self.poll)
    def export(self):
        if self.busy or not self.data: messagebox.showinfo('PC Doctor','Conclua um diagnóstico primeiro.'); return
        path=filedialog.asksaveasfilename(defaultextension='.html',filetypes=[('Relatório HTML','*.html')]);
        if not path:return
        try:
            content='<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>PC Doctor</title><style>body{background:#090c12;color:#e5edf6;font:16px Segoe UI,sans-serif;max-width:1000px;margin:40px auto;padding:20px}h1,h2{color:#39bdf8}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#151b25;padding:20px}</style><h1>PC Doctor — Relatório técnico</h1><p>'+html.escape(self.started)+f' | Período: {self.period} dias</p><p>Diagnóstico inicial; até 300 eventos por consulta. Dados ausentes não comprovam saúde.</p>'
            state,title=conclusion(self.data)
            content+='<h2>'+html.escape(title)+'</h2>'
            for name in SCRIPTS:
                st,msg,advice=evaluate(name,self.data.get(name)); content+='<h3>'+html.escape(name+' — '+st)+'</h3><p>'+html.escape(msg+' '+advice)+'</p>'
            for name,item in self.data.items(): content+='<h2>'+html.escape(name)+'</h2><pre>'+html.escape(('' if item['ok'] else 'Falha: ')+pretty(item['value']))+'</pre>'
            with open(path,'w',encoding='utf-8') as f:f.write(content+'</html>')
            messagebox.showinfo('PC Doctor','Relatório salvo.')
        except OSError as e:messagebox.showerror('PC Doctor',str(e))

if __name__=='__main__': App().mainloop()
} | Select-Object -First 300 @{n='Data';e={$_.TimeCreated.ToString('yyyy-MM-dd HH:mm:ss')}},Id,ProviderName,LevelDisplayName,Level,Message)} catch {if($_.FullyQualifiedErrorId -notlike 'NoMatchingEventsFound*'){throw}}; ConvertTo-Json -InputObject $e -Depth 4''',
'Componentes': r'''$cpu=@(Get-CimInstance Win32_Processor | Select-Object Manufacturer,Name,NumberOfCores,NumberOfLogicalProcessors); $ram=@(Get-CimInstance Win32_PhysicalMemory | Select-Object Manufacturer,PartNumber,DeviceLocator,@{n='Capacidade_GB';e={[math]::Round($_.Capacity/1GB,2)}},Speed,ConfiguredClockSpeed); $gpu=@(Get-CimInstance Win32_VideoController | Select-Object Name,AdapterCompatibility,VideoProcessor,DriverVersion); $board=@(Get-CimInstance Win32_BaseBoard | Select-Object Manufacturer,Product,Version); $disk=@(Get-CimInstance Win32_DiskDrive | Select-Object Manufacturer,Model,InterfaceType,@{n='Capacidade_GB';e={[math]::Round($_.Size/1GB,2)}}); [pscustomobject]@{Processadores=$cpu; Memorias=$ram; PlacasDeVideo=$gpu; PlacasMae=$board; Discos=$disk} | ConvertTo-Json -Depth 6'''
}

def pretty(value):
    if value is None: return 'Indisponivel'
    if isinstance(value,dict): return '\n'.join(f'{k}: {pretty(v)}' for k,v in value.items())
    if isinstance(value,list): return '\n\n'.join(pretty(v) for v in value) if value else 'Nenhum registro retornado.'
    return str(value)

class App(tk.Tk):
    def __init__(self):
        super().__init__(); self.title('PC Doctor | Advanced Diagnostics'); self.geometry('1100x720'); self.minsize(850,550); self.configure(bg=BG); self.data={}; self.q=queue.Queue(); self.busy=False; self.days=tk.StringVar(value='30'); self.current='Visão geral'
        side=tk.Frame(self,bg=PANEL,width=220); side.pack(side='left',fill='y'); side.pack_propagate(False)
        tk.Label(side,text='PC DOCTOR',font=('Segoe UI',19,'bold'),fg=BLUE,bg=PANEL).pack(pady=(30,2)); tk.Label(side,text='ADVANCED DIAGNOSTICS',fg=MUTED,bg=PANEL,font=('Segoe UI',9)).pack(pady=(0,28))
        for name in ['Visão geral',*SCRIPTS]:
            tk.Button(side,text=name,anchor='w',padx=18,pady=10,bg=PANEL,fg=TEXT,activebackground='#233346',activeforeground=BLUE,bd=0,font=('Segoe UI',11),command=lambda n=name:self.show(n)).pack(fill='x',padx=8)
        tk.Label(side,text='v0.1 | Somente leitura',bg=PANEL,fg=MUTED).pack(side='bottom',pady=20)
        main=tk.Frame(self,bg=BG); main.pack(side='left',fill='both',expand=True,padx=25,pady=25)
        bar=tk.Frame(main,bg=BG); bar.pack(fill='x'); self.heading=tk.Label(bar,text='',bg=BG,fg=TEXT,font=('Segoe UI',24,'bold')); self.heading.pack(side='left')
        tk.Button(bar,text='Exportar HTML',command=self.export,bg=PANEL,fg=TEXT,bd=0,padx=12,pady=8).pack(side='right',padx=4)
        controls=tk.Frame(main,bg=BG); controls.pack(fill='x',pady=15); tk.Label(controls,text='Período de eventos (dias):',bg=BG,fg=MUTED).pack(side='left'); ttk.Combobox(controls,textvariable=self.days,values=['7','15','30','90'],state='readonly',width=5).pack(side='left',padx=8); self.scan=tk.Button(controls,text='Executar diagnóstico',command=self.start,bg=BLUE,fg=BG,bd=0,padx=15,pady=8,font=('Segoe UI',10,'bold')); self.scan.pack(side='right')
        self.status=tk.Label(main,text='Pronto para coletar dados reais.',bg=BG,fg=MUTED,anchor='w'); self.status.pack(fill='x',pady=(0,8)); self.cards=tk.Frame(main,bg=BG); self.cards.pack(fill='x'); body=tk.Frame(main,bg=PANEL); body.pack(fill='both',expand=True,pady=(12,0)); scroll=tk.Scrollbar(body); scroll.pack(side='right',fill='y'); self.out=tk.Text(body,bg=PANEL,fg=TEXT,font=('Consolas',11),wrap='word',bd=0,padx=15,pady=15,yscrollcommand=scroll.set); self.out.pack(fill='both',expand=True); scroll.config(command=self.out.yview); self.show(self.current); self.after(100,self.poll)
    def show(self,name):
        self.current=name; self.heading.config(text=name)
        for w in self.cards.winfo_children(): w.destroy()
        if name=='Visão geral':
            for i,(label,key) in enumerate([('Hardware','Hardware'),('Discos','Armazenamento'),('Desligamentos','Desligamentos'),('Eventos de disco','Erros de disco')]):
                item=self.data.get(key); val='—' if item is None else ('Falha' if not item['ok'] else str(len(item['value'])) if isinstance(item['value'],list) else str(len(item['value'].get('Discos',[]))) if key=='Armazenamento' else 'Coletado'); f=tk.Frame(self.cards,bg=PANEL); f.grid(row=i//2,column=i%2,sticky='ew',padx=4,pady=4); self.cards.columnconfigure(i%2,weight=1); tk.Label(f,text=label,bg=PANEL,fg=MUTED,font=('Segoe UI',10)).pack(anchor='w',padx=12,pady=(10,0)); tk.Label(f,text=val,bg=PANEL,fg=BLUE,font=('Segoe UI',20,'bold')).pack(anchor='w',padx=12,pady=(0,10))
            s='Diagnóstico inicial — não substitui testes físicos.\n\n'; s+='Eventos limitados a até 300 registros por consulta; 41 e 6008 podem descrever a mesma ocorrência.\nDados SMART indisponíveis não significam disco saudável.\n\n'; s+='\n'.join(k+': '+('Coletado' if v['ok'] else 'Falha: '+str(v['value'])) for k,v in self.data.items())
        else:
            item=self.data.get(name); s='Execute o diagnóstico para consultar este módulo.' if item is None else pretty(item['value']) if item['ok'] else 'Consulta indisponível: '+str(item['value'])
        self.out.config(state='normal'); self.out.delete('1.0','end'); self.out.insert('1.0',s); self.out.config(state='disabled')
    def start(self):
        if self.busy:return
        self.busy=True; self.data={}; self.scan.config(state='disabled'); days=int(self.days.get()); self.period=days; self.started=datetime.datetime.now().isoformat(timespec='seconds'); self.show(self.current)
        def run():
            for name,script in SCRIPTS.items():
                self.q.put(('status',name))
                try: item={'ok':True,'value':ps(script.replace('DAYS',str(days)))}
                except Exception as e: item={'ok':False,'value':str(e)}
                self.q.put(('data',name,item))
            self.q.put(('done',))
        threading.Thread(target=run,daemon=True).start()
    def poll(self):
        try:
            while True:
                msg=self.q.get_nowait()
                if msg[0]=='status': self.status.config(text='Consultando: '+msg[1])
                elif msg[0]=='data': self.data[msg[1]]=msg[2]; self.show(self.current)
                else: self.busy=False; self.scan.config(state='normal'); self.status.config(text='Coleta concluída. Consulte os módulos e eventuais limitações.')
        except queue.Empty: pass
        self.after(100,self.poll)
    def export(self):
        if self.busy or not self.data: messagebox.showinfo('PC Doctor','Conclua um diagnóstico primeiro.'); return
        path=filedialog.asksaveasfilename(defaultextension='.html',filetypes=[('Relatório HTML','*.html')]);
        if not path:return
        try:
            content='<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>PC Doctor</title><style>body{background:#090c12;color:#e5edf6;font:16px Segoe UI,sans-serif;max-width:1000px;margin:40px auto;padding:20px}h1,h2{color:#39bdf8}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#151b25;padding:20px}</style><h1>PC Doctor — Relatório técnico</h1><p>'+html.escape(self.started)+f' | Período: {self.period} dias</p><p>Diagnóstico inicial; até 300 eventos por consulta. Dados ausentes não comprovam saúde.</p>'
            for name,item in self.data.items(): content+='<h2>'+html.escape(name)+'</h2><pre>'+html.escape(('' if item['ok'] else 'Falha: ')+pretty(item['value']))+'</pre>'
            with open(path,'w',encoding='utf-8') as f:f.write(content+'</html>')
            messagebox.showinfo('PC Doctor','Relatório salvo.')
        except OSError as e:messagebox.showerror('PC Doctor',str(e))

if __name__=='__main__': App().mainloop()
