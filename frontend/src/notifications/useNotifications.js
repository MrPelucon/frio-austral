import {useEffect,useState} from 'react';
import {api,errorMessage,sessionGeneration} from '../api/client.js';
import {emptyState,restoreState,reconcileNotifications,markRead} from './notificationPolicy.js';

const initial = key => {
  try { return restoreState(localStorage.getItem(key)); }
  catch { return emptyState(); }
};

export function useNotifications(userId) {
  const key='friotrack-notices-v1:'+userId;
  const [state,setState]=useState(()=>({items:[],queue:[],memory:initial(key),checkedAt:null,error:'',loading:true}));
  useEffect(()=>{
    let active=true,busy=false;
    const expected=sessionGeneration(),controller=new AbortController();
    async function poll(){
      if(!active||busy||expected!==sessionGeneration())return;
      busy=true;
      try{
        const {data}=await api.get('/api/v1/notifications/',{signal:controller.signal});
        if(!active||expected!==sessionGeneration())return;
        setState(old=>{
          const items=data.items, next=reconcileNotifications(items,old.memory);
          const ids=new Set(items.map(item=>item.id));
          const read=new Set(next.read);
          const queue=[...new Set([...old.queue,...next.fresh])].filter(id=>ids.has(id)&&!read.has(id));
          return {items,queue,memory:{read:next.read,announced:next.announced},checkedAt:data.checked_at,error:'',loading:false};
        });
      }catch(error){
        if(!active||expected!==sessionGeneration())return;
        setState(old=>({...old,...([401,403].includes(error.response?.status)?{items:[],queue:[]}:{}),
          loading:false,error:errorMessage(error)||'No se pudieron consultar los avisos.'}));
      }finally{busy=false;}
    }
    poll();
    const timer=setInterval(poll,5000);
    window.addEventListener('focus',poll);
    return ()=>{active=false;controller.abort();clearInterval(timer);window.removeEventListener('focus',poll);};
  },[key]);

  useEffect(()=>{
    if(state.checkedAt&&!state.error){
      try {localStorage.setItem(key,JSON.stringify(state.memory));}catch{/* almacenamiento deshabilitado */}
    }
  },[key,state.memory,state.checkedAt,state.error]);

  function read(ids){
    setState(old=>({...old,memory:markRead(old.memory,ids),queue:old.queue.filter(id=>!ids.includes(id))}));
  }
  function dismiss(id){setState(old=>({...old,queue:old.queue.filter(value=>value!==id)}));}
  const unread=state.items.filter(item=>!state.memory.read.includes(item.id)).length;
  const toasts=(state.error?[]:state.queue.slice(0,3)).map(id=>state.items.find(item=>item.id===id)).filter(Boolean);
  return {...state,unread,toasts,read,dismiss};
}
