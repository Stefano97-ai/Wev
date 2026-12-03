(()=>{
const root=document.getElementById('sipra');root.style.position='relative';
const icons={home:'M3 10 12 3l9 7v11h-6v-7H9v7H3z',users:'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M17 4a4 4 0 0 1 0 8 M22 21v-2a4 4 0 0 0-3-4',calendar:'M4 5h16v16H4z M8 2v6 M16 2v6 M4 11h16',book:'M5 3h14v18H5z M8 7h8 M8 11h8 M8 15h5',brain:'M12 3v18 M12 5c-5-5-10 1-6 5-6 4-1 10 6 8 M12 5c5-5 10 1 6 5 6 4 1 10-6 8',chart:'M3 3v18h18 M7 16v-5 M12 16V6 M17 16V9',history:'M3 12a9 9 0 1 1 3 7 M3 4v8h8 M12 7v6l4 2',db:'M4 6c0-5 16-5 16 0s-16 5-16 0 M4 6v12c0 5 16 5 16 0V6 M4 12c0 5 16 5 16 0',settings:'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8 M12 2v3 M12 19v3 M2 12h3 M19 12h3 M5 5l2 2 M17 17l2 2 M19 5l-2 2 M7 17l-2 2',check:'M3 12l6 6L21 6',file:'M5 3h9l5 5v13H5z M14 3v6h5 M8 13h8 M8 17h8'};
const svg=k=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[k]||icons.book}"/></svg>`;
const groups=[['General',[['Inicio','home']]],['Gestión académica',[['Estudiantes','users'],['Periodos académicos','calendar'],['Registros académicos','book']]],['Predicción y seguimiento',[['Predicción individual','brain'],['Predicción masiva','users'],['Seguimiento académico','check'],['Historial','history']]],['Machine Learning',[['Datasets','db'],['Modelos ML','brain'],['Entrenamiento','settings'],['Evaluación de modelos','chart']]],['Administración',[['Reportes','file'],['Configuración','settings']]]];
let students=[],periods=[],models=[],datasets=[],history=[],latest=[],follow=[],jobs=[],config={days:7,min:100},predictionCount=0;
let page='Inicio',query='',filter='Todos',periodFilter='Todos',stage='E2',selected='',result=null,mode='record',modal=null,pageNumber=1,busy=false,loading=true,loadError='',modelFilter='',batchIds=new Set();
const manualValues={};
const colors={Bajo:'#dc2626',Medio:'#d97706',Alto:'#16a34a'};
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const grade=v=>v==null?'—':v;
const cls=v=>v==null?null:v<10?'Bajo':v<14?'Medio':'Alto';
const date=v=>v?new Date(v).toLocaleString('es-PE'):'—';
const pill=v=>'<span class="pill '+(['Bajo','Medio','Alto','Activo','Completado','Candidato','Fallido'].includes(v)?v.toLowerCase():'neutral')+'">'+esc(v||'Sin resultado')+'</span>';
const btn=(label,action,primary=false)=>'<button type="button" class="btn '+(primary?'primary':'')+'" data-act="'+esc(action)+'">'+esc(label)+'</button>';
const link=(label,action)=>'<button type="button" class="link" data-act="'+esc(action)+'">'+esc(label)+'</button>';
const heading=(title,description,actions='')=>'<div class="heading"><div><h1>'+esc(title)+'</h1><div class="muted">'+esc(description)+'</div></div>'+actions+'</div>';
const panel=(title,content,extra='')=>'<section class="panel '+extra+'">'+(title?'<h2>'+esc(title)+'</h2>':'')+content+'</section>';
const table=(heads,rows)=>'<div class="tablewrap"><table><thead><tr>'+heads.map(h=>'<th>'+esc(h)+'</th>').join('')+'</tr></thead><tbody>'+(rows.length?rows.map(r=>'<tr>'+r.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join(''):'<tr><td class="empty" colspan="'+heads.length+'">No hay registros para mostrar.</td></tr>')+'</tbody></table></div>';
const opt=(arr,value)=>arr.map(x=>'<option value="'+esc(x)+'" '+(String(x)===String(value)?'selected':'')+'>'+esc(x)+'</option>').join('');
const metric=(label,v,color='#2563eb')=>'<div class="between"><span>'+esc(label)+'</span><b>'+Number(v).toFixed(2)+'%</b></div><div class="bar"><div style="width:'+Math.max(0,Math.min(100,v))+'%;background:'+color+'"></div></div>';
const kpi=(label,value,caption)=>'<div class="kpi"><span class="muted">'+esc(label)+'</span><strong>'+esc(value)+'</strong><small>'+esc(caption)+'</small></div>';
const notice=message=>'<div class="notice">'+esc(message)+'</div>';
const student=id=>students.find(s=>s.id===id);
const activeModel=()=>models.find(m=>m.stage===stage&&m.active);
const valid=(s,step=stage)=>s&&s.active&&Number.isInteger(s.age)&&Number.isInteger(s.failures)&&Number.isInteger(s.travel)&&(step==='E0'||s.g1!=null)&&(step!=='E2'||s.g2!=null);
const filtered=()=>students.filter(s=>(s.name+' '+s.id+' '+s.subject).toLowerCase().includes(query.toLowerCase())&&(filter==='Todos'||(filter==='Activos'?s.active:!s.active))&&(periodFilter==='Todos'||s.period===periodFilter));
function pagination(rows){
 const pages=Math.max(1,Math.ceil(rows.length/25));pageNumber=Math.min(pageNumber,pages);
 return {rows:rows.slice((pageNumber-1)*25,pageNumber*25),html:'<div class="between pager"><span class="muted">'+rows.length+' registros · Página '+pageNumber+' de '+pages+'</span><div>'+btn('Anterior','prev')+btn('Siguiente','next:'+pages)+'</div></div>'};
}
function tools(){
 return '<div class="tools"><input id="search" aria-label="Buscar registros" placeholder="Buscar por código, nombre o asignatura" value="'+esc(query)+'"><select id="period-filter" aria-label="Filtrar periodo">'+opt(['Todos',...periods.map(p=>p.code)],periodFilter)+'</select><select id="filter" aria-label="Filtrar estado">'+opt(['Todos','Activos','Inactivos'],filter)+'</select></div>';
}
function stages(){
 return '<div class="stage" role="group" aria-label="Etapa de predicción">'+['E0','E1','E2'].map((s,i)=>'<button type="button" data-act="stage:'+s+'" aria-pressed="'+(stage===s)+'" class="'+(stage===s?'on':'')+'"><b>'+s+'</b>'+['Inicio','Primer parcial','Segundo parcial'][i]+'</button>').join('')+'</div>';
}
function resultView(r){
 if(!r)return '<div class="empty">'+svg('brain')+'<h3>Tu resultado aparecerá aquí</h3><p>Selecciona un registro o completa los datos.</p></div>';
 const probs=r.probabilities||Object.fromEntries(['Bajo','Medio','Alto'].map((k,i)=>[k,r.p[i]/100]));
 return '<div class="result">'+pill(r.level)+'<p>Rendimiento estimado</p><p class="muted">'+esc(r.stage||stage)+' · '+esc(r.model_id||'')+'</p></div>'+
 ['Bajo','Medio','Alto'].map(k=>metric(k,(probs[k]||0)*100,colors[k])).join('')+'<p class="muted">Predicción guardada en el historial. Orienta el acompañamiento docente; no determina decisiones académicas.</p>';
}
function historyTable(rows){
 return table(['Registro','Etapa','Resultado','Modelo','Fecha','Estado'],rows.map(h=>[h.student?link(h.name,'detail:'+h.student):esc(h.name),esc(h.stage),pill(h.level),esc(h.model_id),esc(date(h.date)),h.stale?pill('Datos modificados'):pill('Registrado')]));
}
function dashboard(){
 const counts=['Bajo','Medio','Alto'].map(k=>latest.filter(h=>!h.stale&&h.level===k).length),total=counts.reduce((a,b)=>a+b,0),n=total||1;
 return heading('Inicio','Indicadores calculados desde PostgreSQL.',btn('Nueva predicción','go:Predicción individual',true))+
 '<div class="cards">'+kpi('Registros académicos',students.length,'Dataset histórico y registros manuales')+kpi('Predicciones',predictionCount,'Resultados guardados')+kpi('Rendimiento bajo',counts[0],'Último resultado vigente por registro')+kpi('Modelos activos',models.filter(m=>m.active).length,'Versiones reales por etapa')+'</div>'+
 '<div class="two">'+panel('Distribución del rendimiento',total?'<div class="distribution"><div class="donut" style="background:conic-gradient('+colors.Bajo+' 0 '+counts[0]/n*100+'%,'+colors.Medio+' '+counts[0]/n*100+'% '+(counts[0]+counts[1])/n*100+'%,'+colors.Alto+' '+(counts[0]+counts[1])/n*100+'% 100%)"><div class="donutinner"><strong>'+total+'</strong><span>Con resultado</span></div></div><div>'+['Bajo','Medio','Alto'].map((k,i)=>'<p class="legend"><span class="dot" style="background:'+colors[k]+'"></span>'+k+' <b>'+counts[i]+'</b></p>').join('')+'</div></div>':'<p class="muted">Ejecuta una predicción para mostrar la distribución.</p>')+
 panel('Precisión medida de los modelos',models.filter(m=>m.active).sort((a,b)=>a.stage.localeCompare(b.stage)).map(m=>metric(m.stage+' · '+m.name,m.acc)).join('')+'<p class="muted">Evaluación sobre '+(models[0]?.metadata.test_rows||0)+' registros reservados por grupos. No es una garantía sobre nuevos estudiantes.</p>')+'</div>'+
 notice('Los registros UCI son observaciones anónimas, no personas identificadas. Una misma persona puede aparecer en ambas asignaturas. Las predicciones sobre este histórico son retrospectivas; algunas filas participaron en entrenamiento.')+
 panel('Registros que requieren atención',table(['Registro','Etapa','Rendimiento','Prob. bajo','Acción'],latest.filter(h=>!h.stale&&h.level==='Bajo').slice(0,8).map(h=>[esc(h.name),h.stage,pill(h.level),h.p[0].toFixed(1)+'%',link('Ver ficha','detail:'+h.student)]))+link('Ver todo el seguimiento','go:Seguimiento académico'));
}
function studentsPage(){
 const p=pagination(filtered());
 return heading('Estudiantes','Registros anónimos del dataset y fichas manuales persistentes.',btn('Nuevo estudiante','new-student',true))+panel('',tools()+table(['Código','Nombre / referencia','Edad','Asignatura','Periodo','Estado','Acciones'],p.rows.map(s=>[esc(s.id),esc(s.name),s.age,esc(s.subject),esc(s.period),pill(s.active?'Activo':'Inactivo'),link('Ver','detail:'+s.id)+link('Editar','edit-student:'+s.id)]))+p.html);
}
function detail(){
 const s=student(selected);if(!s)return studentsPage();
 return heading(s.name,s.id+' · '+s.subject+' · '+s.period,btn('Volver','go:Estudiantes'))+
 panel('Registro académico','<p class="muted">'+esc(s.source)+' · '+s.age+' años · '+s.failures+' desaprobaciones anteriores</p><div class="cards">'+['g1','g2','g3'].map((k,i)=>kpi(k.toUpperCase(),grade(s[k]),['Primer parcial','Segundo parcial','Nota final'][i])).join('')+'</div><div class="tools">'+btn('Editar datos y notas','edit-student:'+s.id)+btn('Realizar predicción','predict-student:'+s.id,true)+'</div>','wide')+
 panel('Historial de predicciones',historyTable(history.filter(h=>h.student===s.id)),'wide')+
 panel('Seguimiento',follow.filter(f=>f.student===s.id).map(f=>'<div class="follow-note"><p>'+esc(f.note)+'</p><p><b>Acción:</b> '+esc(f.action)+'</p><small>'+esc(date(f.date))+'</small></div>').join('')+btn('Agregar observación','follow:'+s.id));
}
function periodPage(){
 return heading('Periodos académicos','Organiza los registros sin atribuir fechas ficticias al dataset.',btn('Nuevo periodo','new-period',true))+panel('',table(['Código','Nombre','Inicio','Fin','Estado','Acción'],periods.map(p=>[esc(p.code),esc(p.name),esc(p.start||'No informado'),esc(p.end||'No informado'),pill(p.status),link('Editar','edit-period:'+p.code)])));
}
function recordPage(){
 const p=pagination(filtered());return heading('Registros académicos','Notas persistentes con historial de cambios.')+panel('',tools()+table(['Registro','Asignatura','G1','G2','G3','Nivel observado','Acción'],p.rows.map(s=>[esc(s.name),esc(s.subject),grade(s.g1),grade(s.g2),grade(s.g3),pill(cls(s.g3)),link('Editar notas','edit-student:'+s.id)]))+p.html);
}
function basicFields(s={}){
 const fields=[['age','Edad',s.age??'',15,22],['failures','Desaprobaciones anteriores',s.failures??'',0,3],['traveltime','Tiempo de traslado (1 a 4)',s.travel??'',1,4],['G1','Nota del primer periodo (G1)',s.g1??'',0,20],['G2','Nota del segundo periodo (G2)',s.g2??'',0,20]];
 return fields.map(([key,label,value,min,max])=>'<label>'+label+'<input name="'+key+'" type="number" min="'+min+'" max="'+max+'" step="1" value="'+value+'" '+(!['G1','G2'].includes(key)?'required':'')+'></label>').join('');
}
function predictionPage(){
 const actives=students.filter(s=>s.active);if(!actives.some(s=>s.id===selected))selected=actives[0]?.id||'';
 const s=student(selected),model=activeModel();
 return heading('Predicción individual','Inferencia real y trazabilidad de cada resultado.')+stages()+
 notice(model?model.name+' · '+model.id+' · Accuracy medida: '+model.acc.toFixed(2)+'%.':'No hay modelo activo para esta etapa.')+
 '<div class="tabs"><button class="tab '+(mode==='record'?'on':'')+'" data-act="mode:record">Registro guardado</button><button class="tab '+(mode==='manual'?'on':'')+'" data-act="mode:manual">Formulario individual</button></div><div class="two">'+
 panel('Datos de entrada',mode==='record'?(s?'<label for="student-select">Registro académico</label><select id="student-select" class="full">'+actives.map(x=>'<option value="'+esc(x.id)+'" '+(x.id===selected?'selected':'')+'>'+esc(x.id+' · '+x.name+' · '+x.subject)+'</option>').join('')+'</select><div class="formgrid"><label>Edad<input readonly value="'+s.age+'"></label><label>Desaprobaciones<input readonly value="'+s.failures+'"></label><label>G1<input readonly value="'+grade(s.g1)+'"></label><label>G2<input readonly value="'+grade(s.g2)+'"></label></div><p class="muted">La nota final G3 nunca se utiliza como entrada del modelo.</p>'+btn('Predecir y guardar','predict',true):'<p>No hay registros activos.</p>'):
 '<form id="manual-form"><div class="formgrid">'+basicFields(manualValues)+'</div><p class="muted">E0 usa edad, desaprobaciones y traslado. E1 añade G1; E2 requiere G1 y G2. El resultado se guarda sin vincularlo a una ficha.</p><button class="btn primary">Predecir y guardar</button><p class="form-error" role="alert"></p></form>')+
 panel('Resultado',resultView(result))+'</div>';
}
function batchPage(){
 const p=pagination(filtered().filter(s=>s.active));
 return heading('Predicción masiva','Ejecuta y guarda resultados con el modelo activo de la etapa.')+stages()+panel('',tools()+
 '<div class="tools">'+btn('Seleccionar disponibles del filtro','select-batch')+btn('Limpiar selección','clear-batch')+btn('Predecir '+batchIds.size+' seleccionados','run-batch',true)+'</div>'+
 table(['Seleccionar','Registro','G1','G2','Disponibilidad'],p.rows.map(s=>['<input type="checkbox" aria-label="Seleccionar '+esc(s.id)+'" data-batch="'+esc(s.id)+'" '+(batchIds.has(s.id)?'checked':'')+' '+(!valid(s)?'disabled':'')+'>',esc(s.name),grade(s.g1),grade(s.g2),pill(valid(s)?'Listo':'Faltan datos')]))+p.html);
}
function followPage(){
 const p=pagination(latest.filter(h=>h.level==='Bajo'&&!h.stale&&(h.name+' '+h.student).toLowerCase().includes(query.toLowerCase())));
 return heading('Seguimiento académico','Prioriza el acompañamiento a partir de resultados vigentes.')+panel('', '<div class="tools"><input id="search" aria-label="Buscar registros" placeholder="Buscar registro" value="'+esc(query)+'"></div>'+
 table(['Registro','Etapa','Probabilidad baja','Acción'],p.rows.map(h=>[link(h.name,'detail:'+h.student),h.stage,h.p[0].toFixed(2)+'%',link('Agregar observación','follow:'+h.student)]))+p.html,'wide')+
 panel('Observaciones guardadas',table(['Registro','Observación','Acción de apoyo','Fecha'],follow.slice(0,50).map(f=>[esc(student(f.student)?.name||f.student),esc(f.note),esc(f.action),esc(date(f.date))])));
}
function historyPage(){
 const p=pagination(history.filter(h=>(h.name+' '+h.model_id+' '+h.stage).toLowerCase().includes(query.toLowerCase())));
 return heading('Historial','Últimos 2.000 resultados. El CSV incluye el historial completo.')+panel('', '<div class="tools"><input id="search" aria-label="Buscar registros" placeholder="Buscar registro, modelo o etapa" value="'+esc(query)+'"></div>'+historyTable(p.rows)+p.html);
}
function datasetsPage(){
 return heading('Datasets','Archivos originales conservados, importación validada y control de duplicados.')+
 panel('Versiones disponibles',table(['Dataset','Filas','Origen y alcance','Archivo'],datasets.map(d=>[esc(d.name),d.rows,esc(d.description),'<a class="link" href="/api/dataset.csv?id='+encodeURIComponent(d.id)+'" download="'+esc(d.id)+'.csv">Descargar CSV</a>'])),'wide')+
 panel('Importar registros','<form id="import-form"><p class="muted">CSV separado por coma o punto y coma. Columnas: age, failures, traveltime, G1, G2. Opcionales: G3, name, asignatura. Máximo 3 MB; todas las filas se validan antes de guardar.</p><div class="formgrid"><label>Archivo CSV<input name="file" type="file" accept=".csv,text/csv" required></label><label>Periodo<select name="period">'+opt(periods.map(p=>p.code),'UCI-HIST')+'</select></label></div><button class="btn primary">Importar a PostgreSQL</button><p class="form-error" role="alert"></p></form>');
}
function modelsPage(){
 return heading('Modelos ML','Versiones entrenadas, métricas verificables y activación por etapa.')+
 notice('El 86.75% del prototipo es una referencia histórica no reproducida. Los porcentajes de esta tabla son mediciones de las nuevas versiones reconstruidas.')+
 panel('',table(['Versión','Etapa','Modelo','Accuracy','F1 macro','Estado','Acción'],models.map(m=>[esc(m.id),m.stage,esc(m.name),m.acc.toFixed(2)+'%',m.f1.toFixed(2)+'%',pill(m.status),m.active?link('Evaluación','evaluate:'+m.id):btn('Activar versión','activate:'+m.id)])));
}
function trainingPage(){
 return heading('Entrenamiento','Entrena una nueva versión candidata sin sustituir el modelo activo.')+
 panel('Regresión logística','<form id="training-form"><p>Dataset original de Student Performance. StandardScaler, C=1 y ponderación de clases. Separación por grupos, semilla 42. No se eliminan filas del conjunto de prueba.</p><div class="formgrid"><label>Etapa<select name="stage">'+opt(['E0','E1','E2'],'E2')+'</select></label><label>Dataset<input readonly value="Student Performance original"></label></div><p class="muted">Este procedimiento reconstruido no reproduce la búsqueda de ajustes del experimento histórico. Los datasets importados quedan disponibles para gestión; no se incorporan automáticamente a esta receta de entrenamiento.</p><button class="btn primary">Entrenar modelo real</button><p class="form-error" role="alert"></p></form>','wide')+
 panel('Ejecuciones',table(['Ejecución','Estado','Resultado','Fecha'],jobs.map(j=>[esc(j.id),pill(j.status),esc(j.detail),esc(date(j.created_at))]))+btn('Actualizar ejecuciones','refresh'));
}
function evaluationPage(){
 const m=models.find(x=>x.id===modelFilter)||models.find(x=>x.stage==='E2'&&x.active)||models[0];if(!m)return heading('Evaluación de modelos','Todavía no hay modelos.');
 const d=m.metadata;
 return heading('Evaluación de modelos','Métricas calculadas sobre registros reservados.')+
 panel('', '<label for="model-filter">Versión del modelo</label><select id="model-filter" class="full">'+models.map(x=>'<option value="'+esc(x.id)+'" '+(x.id===m.id?'selected':'')+'>'+esc(x.stage+' · '+x.name+' · '+x.id)+'</option>').join('')+'</select>','wide')+
 '<div class="two">'+panel(m.name+' · '+m.stage,metric('Accuracy',m.acc)+metric('F1 macro',m.f1)+metric('Recall de rendimiento bajo',m.rec,colors.Bajo))+
 panel('Matriz de confusión', '<p class="muted">Filas: nivel observado. Columnas: nivel predicho.</p>'+table(['Observado / Predicho',...d.labels],d.confusion_matrix.map((row,i)=>[esc(d.labels[i]),...row])))+'</div>'+
 panel('Protocolo y trazabilidad','<p>'+esc(d.evaluation)+'</p><p><b>Entrenamiento:</b> '+d.train_rows+' registros · <b>Prueba:</b> '+d.test_rows+' registros.</p><p><b>Variables:</b> '+esc(d.features.join(', '))+'</p><p>'+esc(d.limitations)+'</p><p class="muted">Hash del dataset: '+esc(d.dataset_sha256)+'</p><p>'+esc(d.recipe)+'</p>');
}
function reportsPage(){
 const p=pagination(history);
 return heading('Reportes','Resultados reales con modelo, etapa y fecha.')+panel('Reporte de rendimiento','<div class="tools"><a class="btn primary" href="/api/report.csv" download="sipra-predicciones.csv">Descargar CSV completo</a>'+btn('Imprimir / guardar PDF','print')+'</div><p class="muted">La impresión incluye la página de resultados visible; el CSV contiene el historial completo.</p>'+historyTable(p.rows)+p.html);
}
function settingsPage(){
 return heading('Configuración','Preferencias guardadas en PostgreSQL.')+panel('Seguimiento y entrenamiento','<form id="settings-form"><div class="formgrid"><label>Intervalo orientativo de seguimiento (días)<input name="days" type="number" min="1" max="365" value="'+config.days+'" required></label><label>Mínimo de registros para entrenar<input name="min" type="number" min="10" max="1000000" value="'+config.min+'" required></label></div><p class="muted">El intervalo es una referencia para el docente; no envía avisos ni programa entrenamientos automáticos.</p><button class="btn primary">Guardar preferencias</button><p class="form-error" role="alert"></p></form>')+
 notice('Servicio local · PostgreSQL independiente · Sin autenticación multiusuario. La base y las credenciales permanecen en este equipo.');
}
function editPage(){
 const s=student(modal.id),field=(label,key,value,type='text',extra='')=>'<label>'+label+'<input name="'+key+'" type="'+type+'" value="'+esc(value??'')+'" '+extra+'></label>';
 let title,content;
 if(modal.kind==='student'){
 title=s?'Editar registro':'Nuevo estudiante';
 content=field('Nombre o referencia','name',s?.name,'text','required maxlength="100"')+
 '<label>Periodo<select name="period">'+opt(periods.map(p=>p.code),s?.period||periods[0]?.code)+'</select></label>'+
 field('Asignatura / contexto','subject',s?.subject||'General','text','required maxlength="60"')+
 '<label>Estado<select name="active">'+opt(['Activo','Inactivo'],s?.active===false?'Inactivo':'Activo')+'</select></label>'+basicFields(s)+
 field('Nota final G3 (solo resultado observado)','G3',s?.g3,'number','min="0" max="20" step="1"');
 }else if(modal.kind==='period'){
 const p=periods.find(x=>x.code===modal.id);title=p?'Editar periodo':'Nuevo periodo';
 content=field('Código','code',p?.code,'text','required maxlength="40" '+(p?'readonly':''))+
 field('Nombre','name',p?.name,'text','required maxlength="100"')+field('Inicio','start',p?.start,'date')+field('Fin','end',p?.end,'date')+
 '<label>Estado<select name="status">'+opt(['Planificado','Activo','Finalizado'],p?.status||'Planificado')+'</select></label>';
 }else{title='Observación · '+(s?.name||modal.id);content='<label>Observación<textarea name="note" rows="4" maxlength="1000" required></textarea></label><label>Acción de acompañamiento<textarea name="action" rows="4" maxlength="1000" required></textarea></label>'}
 return heading(title,'Los cambios se guardarán en la base de datos.',btn('Cancelar','cancel-edit'))+
 '<form id="edit-form" class="panel"><div class="formgrid">'+content+'</div><p class="form-error" role="alert"></p><button class="btn primary">Guardar cambios</button></form>';
}
const pages={'Inicio':dashboard,'Estudiantes':studentsPage,'Detalle':detail,'Periodos académicos':periodPage,'Registros académicos':recordPage,'Predicción individual':predictionPage,'Predicción masiva':batchPage,'Seguimiento académico':followPage,'Historial':historyPage,'Datasets':datasetsPage,'Modelos ML':modelsPage,'Entrenamiento':trainingPage,'Evaluación de modelos':evaluationPage,'Reportes':reportsPage,'Configuración':settingsPage};
function render(){
 const active=page==='Detalle'?'Estudiantes':page;
 root.innerHTML='<a class="skip" href="#main-content">Saltar al contenido</a><aside aria-label="Navegación principal"><div class="brand"><div class="logo">'+svg('chart')+'</div><div><b>SIPRA</b><small>Rendimiento académico</small></div></div><nav>'+
 groups.map(([label,items])=>'<div class="navlabel">'+label+'</div>'+items.map(([name,icon])=>'<button class="nav '+(active===name?'active':'')+'" data-act="go:'+name+'" title="'+name+'" aria-label="'+name+'" '+(active===name?'aria-current="page"':'')+'>'+svg(icon)+'<span>'+name+'</span></button>').join('')).join('')+
 '</nav><div class="foot">SIPRA · Sistema local<br>Datos persistentes en PostgreSQL</div></aside><main><header><span class="breadcrumb">SIPRA <span>/</span>'+esc(page)+'</span><div class="headright"><span class="pill '+(loadError?'bajo':'activo')+' desktop">'+(loadError?'Sin conexión':'PostgreSQL · Local')+'</span>'+btn('Actualizar','refresh')+'</div></header><div class="content" id="main-content" tabindex="-1">'+
 (loading?heading('Cargando SIPRA','Consultando la base de datos…'):loadError?heading('No se pudo cargar SIPRA',loadError,btn('Reintentar','refresh',true)):modal?editPage():pages[page]())+
 '</div><footer>Apoyo al seguimiento docente <span>Datos y resultados guardados en este equipo.</span></footer></main><div id="notifications" role="status" aria-live="polite"></div>';
 document.title=page+' · SIPRA';
}
async function api(path,data){
 const response=await fetch(path,data===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
 let result;try{result=await response.json()}catch{throw new Error('El servicio devolvió una respuesta inválida. Reinicia SIPRA.')}
 if(!response.ok)throw new Error(result.error||'No se pudo completar la operación.');return result;
}
async function refresh(){
 const s=await api('/api/state');({students,periods,models,datasets,history,latest,follow,jobs,config}=s);predictionCount=s.prediction_count;
 loading=false;loadError='';render();
}
function navigate(name){if(busy)return;page=name;modal=null;query='';filter='Todos';periodFilter='Todos';pageNumber=1;result=null;render();root.querySelector('#main-content').focus()}
let toastTimer;
function toast(message){const el=root.querySelector('#notifications');if(!el)return;el.className='toast';el.textContent=message;clearTimeout(toastTimer);toastTimer=setTimeout(()=>{el.textContent='';el.className=''},6500)}
async function perform(button,fn){
 if(busy)return;busy=true;root.setAttribute('aria-busy','true');const old=button?.textContent;
 if(button){button.disabled=true;button.textContent='Procesando…'}
 try{await fn()}catch(e){const error=root.querySelector('.form-error');if(error)error.textContent=e.message;else toast(e.message)}
 finally{busy=false;root.removeAttribute('aria-busy');if(button?.isConnected){button.disabled=false;button.textContent=old}}
}
root.addEventListener('click',async e=>{
 const element=e.target.closest('[data-act]');if(!element||busy)return;
 const [action,...parts]=element.dataset.act.split(':');const value=parts.join(':');
 if(action==='go')return navigate(value);
 if(action==='refresh')return perform(element,async()=>{try{await refresh()}catch(err){loading=false;loadError=err.message;render()}});
 if(action==='prev'){pageNumber=Math.max(1,pageNumber-1);render()}
 if(action==='next'){pageNumber=Math.min(Number(value),pageNumber+1);render()}
 if(action==='stage'){stage=value;result=null;batchIds.clear();render()}
 if(action==='mode'){mode=value;result=null;render()}
 if(action==='detail'){selected=value;navigate('Detalle')}
 if(action==='predict-student'){selected=value;mode='record';navigate('Predicción individual')}
 if(action==='new-student'||action==='edit-student'){modal={kind:'student',id:value,version:student(value)?.version};render()}
 if(action==='new-period'||action==='edit-period'){modal={kind:'period',id:value};render()}
 if(action==='follow'){modal={kind:'follow',id:value};render()}
 if(action==='cancel-edit'){modal=null;render()}
 if(action==='select-batch'){batchIds=new Set(filtered().filter(s=>valid(s)).map(s=>s.id));render()}
 if(action==='clear-batch'){batchIds.clear();render()}
 if(action==='evaluate'){modelFilter=value;navigate('Evaluación de modelos')}
 if(action==='print')window.print();
 if(action==='predict'||action==='run-batch')return perform(element,async()=>{
 const ids=action==='predict'?[selected]:[...batchIds];if(!ids.length||!ids[0])throw new Error('Selecciona al menos un registro.');
 const reply=await api('/api/predictions',{ids,stage,request_id:crypto.randomUUID()});
 result=reply.results[0];await refresh();toast(reply.count+' predicciones guardadas en PostgreSQL.');
 });
 if(action==='activate')return perform(element,async()=>{await api('/api/models/activate',{id:value});await refresh();toast('Versión activada. Las predicciones anteriores conservan su modelo original.');});
});
root.addEventListener('input',e=>{
 if(e.target.id==='search'){const position=e.target.selectionStart;query=e.target.value;pageNumber=1;render();const search=root.querySelector('#search');search.focus();search.setSelectionRange(position,position)}
 if(e.target.closest('#manual-form')){const key=({traveltime:'travel',G1:'g1',G2:'g2'})[e.target.name]||e.target.name;manualValues[key]=e.target.value;result=null;const display=root.querySelector('.result');if(display)display.closest('.panel').innerHTML='<h2>Resultado</h2>'+resultView(null)}
});
root.addEventListener('change',e=>{
 const el=e.target;if(busy)return;
 if(el.dataset.batch){el.checked?batchIds.add(el.dataset.batch):batchIds.delete(el.dataset.batch);render();return}
 if(el.id==='student-select'){selected=el.value;result=null}
 if(el.id==='filter')filter=el.value;
 if(el.id==='period-filter')periodFilter=el.value;
 if(el.id==='model-filter')modelFilter=el.value;
 if(['student-select','filter','period-filter','model-filter'].includes(el.id)){pageNumber=1;render()}
});
root.addEventListener('submit',async e=>{
 e.preventDefault();if(busy)return;const form=e.target,data=Object.fromEntries(new FormData(form)),button=form.querySelector('button');
 const number=v=>v===''?null:Number(v);
 const features=()=>Object.fromEntries(['age','failures','traveltime','G1','G2'].map(k=>[k,number(data[k])]));
 await perform(button,async()=>{
 const error=form.querySelector('.form-error');if(error)error.textContent='';
 if(form.id==='manual-form'){
 const snapshot=JSON.stringify(data);
 const response=await api('/api/predictions',{inputs:features(),stage,request_id:crypto.randomUUID()});
 if(snapshot!==JSON.stringify(Object.fromEntries(new FormData(form)))){await refresh();throw new Error('Los datos cambiaron durante el cálculo. El resultado anterior está en Historial; ejecuta de nuevo con los datos actuales.')}
 result=response.results[0];await refresh();toast('Resultado guardado en el historial.');
 }
 if(form.id==='edit-form'){
 if(modal.kind==='student')await api('/api/students',{id:modal.id||undefined,version:modal.version,name:data.name,period:data.period,subject:data.subject,active:data.active==='Activo',features:features(),g3:number(data.G3)});
 else if(modal.kind==='period')await api('/api/periods',{...data,editing:!!modal.id});
 else await api('/api/followups',{id:modal.id,note:data.note,action:data.action});
 modal=null;await refresh();toast('Cambios guardados en PostgreSQL.');
 }
 if(form.id==='settings-form'){await api('/api/config',{days:Number(data.days),min:Number(data.min)});await refresh();toast('Preferencias guardadas.')}
 if(form.id==='training-form'){await api('/api/training',{stage:data.stage});await refresh();toast('Entrenamiento real iniciado. Actualiza ejecuciones para ver el resultado.')}
 if(form.id==='import-form'){
 const file=form.querySelector('input[type=file]').files[0];if(!file)throw new Error('Selecciona un CSV.');
 if(file.size>3000000)throw new Error('El archivo supera los 3 MB.');
 const response=await api('/api/datasets/import',{name:file.name,period:data.period,csv:await file.text()});
 await refresh();toast(response.count+' registros importados.');}
 });
});
render();
refresh().catch(e=>{loading=false;loadError=e.message;render()});
})();
