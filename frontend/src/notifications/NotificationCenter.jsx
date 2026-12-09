import React,{useEffect,useRef,useState} from 'react';
import {createPortal} from 'react-dom';
import {useNotifications} from './useNotifications.js';
import {notificationHref} from './notificationPolicy.js';

const levels={critical:'Crítico',warning:'Advertencia',info:'Informativo'};
function Bell(){
  return <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4"/></svg>;
}
function NoticeTime({item}){
  return <span className="notice-time">{item.occurred_at
    ?new Date(item.occurred_at).toLocaleString('es-CL')
    :'Condición actual'}</span>;
}
function CriticalToast({item,onDismiss,onRead}){
  // Persistente hasta cerrar, atender o recuperar; no interrumpe el foco.
  return <article className="critical-toast" role="alert">
    <div className="toast-heading"><span>⚠ ALERTA CRÍTICA</span><button type="button" className="notice-close" aria-label="Cerrar aviso emergente" onClick={()=>onDismiss(item.id)}>×</button></div>
    <strong>{item.title}</strong><p>{item.message}</p><NoticeTime item={item}/>
    <a href={notificationHref(item)} onClick={()=>onRead([item.id])}>Ver alerta →</a>
  </article>;
}
export default function NotificationCenter({userId}){
  const n=useNotifications(userId),[open,setOpen]=useState(false),[filter,setFilter]=useState('all');
  const root=useRef(null),trigger=useRef(null),panel=useRef(null);
  useEffect(()=>{
    if(!open)return;
    function outside(event){if(!root.current?.contains(event.target))setOpen(false);}
    function keyboard(event){if(event.key==='Escape'){setOpen(false);trigger.current?.focus();}}
    document.addEventListener('pointerdown',outside);
    document.addEventListener('keydown',keyboard);
    panel.current?.focus();
    return ()=>{document.removeEventListener('pointerdown',outside);document.removeEventListener('keydown',keyboard);};
  },[open]);
  const visible=n.items.filter(item=>filter==='all'||(filter==='unread'?!n.memory.read.includes(item.id):item.severity==='critical'));
  return <div className="notification-center" ref={root}>
    <button type="button" ref={trigger} className="header-button notification-trigger" aria-label={'Notificaciones, '+n.unread+' sin leer'} aria-expanded={open} aria-controls="notification-panel" onClick={()=>setOpen(v=>!v)}>
      <Bell/>{n.unread>0&&<span className="notification-count" aria-hidden="true">{n.unread>99?'99+':n.unread}</span>}
    </button>
    {open&&<section className="notification-panel" id="notification-panel" role="region" aria-label="Centro de notificaciones" ref={panel} tabIndex={-1}>
      <div className="notification-heading"><div><h2>Notificaciones</h2><p>{n.unread} sin leer · Avisos actuales</p></div><button type="button" className="notice-close" aria-label="Cerrar notificaciones" onClick={()=>{setOpen(false);trigger.current?.focus();}}>×</button></div>
      <div className="notification-toolbar"><div className="notice-tabs" aria-label="Filtrar notificaciones">{[['all','Todas'],['unread','Sin leer'],['critical','Críticas']].map(([key,label])=><button type="button" key={key} aria-pressed={filter===key} onClick={()=>setFilter(key)}>{label}</button>)}</div><button type="button" className="notice-mark-all" disabled={!n.unread} onClick={()=>n.read(n.items.map(item=>item.id))}>Marcar todas</button></div>
      {n.error&&<p className="notification-error" role="status">{n.error} Los avisos podrían estar desactualizados.</p>}
      <div className="notification-list">
        {visible.map(item=>{const unread=!n.memory.read.includes(item.id);return <article key={item.id} className={'notification-item '+item.severity+(unread?' unread':'')}>
          <div className="notice-item-heading"><span className={'notice-level '+item.severity}>{levels[item.severity]}</span>{unread&&<span className="unread-dot" aria-label="Sin leer"/>}<NoticeTime item={item}/></div>
          <strong>{item.title}</strong><p>{item.message}</p><div className="notice-actions"><a href={notificationHref(item)} onClick={()=>{n.read([item.id]);setOpen(false);}}>Ver detalle →</a>{unread&&<button type="button" onClick={()=>n.read([item.id])}>Marcar leída</button>}</div>
        </article>;})}
        {!visible.length&&<p className="notification-empty">{n.loading?'Consultando avisos…':n.error?'No se pudo actualizar la lista.':'No hay notificaciones para este filtro.'}</p>}
      </div>
      <div className="notification-footer">{n.checkedAt?'Última consulta: '+new Date(n.checkedAt).toLocaleTimeString('es-CL'):'Esperando conexión'} · Cada 5 s</div>
    </section>}
    {createPortal(<div className="notification-toasts" aria-label="Avisos críticos emergentes">
      {n.toasts.map(item=><CriticalToast key={item.id} item={item} onDismiss={n.dismiss} onRead={n.read}/>)}
      {!n.error&&n.queue.length>3&&<button type="button" className="toast-more" onClick={()=>{setFilter('critical');setOpen(true);}}>Ver {n.queue.length-3} avisos críticos adicionales</button>}
    </div>,document.body)}
  </div>;
}
