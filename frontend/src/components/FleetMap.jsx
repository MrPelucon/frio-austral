import React,{useEffect,useRef,useState} from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import {labels,tempText} from './ui.jsx';
import {positionOf,findVehicle,visibleVehicles} from '../fleetSelection.js';

const palette={NORMAL:'#16a34a',PRECAUCION:'#d97706',ALERTA_CRITICA:'#dc2626',CADENA_ROTA:'#991b1b',SIN_DATOS:'#94a3b8'};
export default function FleetMap({fleet,selectedId='',onSelect,onClear}){
  const element=useRef(null),map=useRef(null),layer=useRef(null),fitted=useRef(false),focused=useRef('');
  const select=useRef(onSelect);
  const [tileError,setTileError]=useState(false);
  const selected=findVehicle(fleet,selectedId),position=positionOf(selected);
  const lat=position?.[0],lon=position?.[1];
  useEffect(()=>{select.current=onSelect;},[onSelect]);
  useEffect(()=>{
    const instance=L.map(element.current,{zoomControl:true,zoomAnimation:false,trackResize:false}).setView([-46,-73],5);
    map.current=instance;
    const tiles=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{
      attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      maxZoom:19
    });
    tiles.on('tileerror',()=>setTileError(true));
    tiles.on('tileload',()=>setTileError(false));
    tiles.addTo(instance);
    layer.current=L.layerGroup().addTo(instance);
    const resize=new ResizeObserver(()=>{if(map.current===instance)instance.invalidateSize({pan:false});});
    resize.observe(element.current);
    return()=>{resize.disconnect();map.current=null;tiles.off('tileload tileerror');instance.stop();instance.remove();layer.current=null;fitted.current=false;focused.current='';};
  },[]);
  useEffect(()=>{
    if(!layer.current)return;
    layer.current.clearLayers();
    const points=[];
    for(const truck of visibleVehicles(fleet,selectedId)){
      const coords=positionOf(truck);
      if(!coords)continue;
      points.push(coords);
      const marker=L.circleMarker(coords,{radius:selectedId?10:7,color:selectedId?'#172136':'#fff',weight:selectedId?3:1.5,fillOpacity:1,fillColor:palette[truck.thermal_state]||palette.SIN_DATOS});
      const label=document.createElement('div');
      label.textContent=truck.code+' · '+tempText(truck.temperature_c)+' · '+(labels[truck.thermal_state]||truck.thermal_state);
      marker.bindTooltip(label,{direction:'top',permanent:Boolean(selectedId),offset:[0,-8]});
      marker.on('click',()=>select.current?.(String(truck.id)));
      marker.addTo(layer.current);
    }
    if(!selectedId){
      focused.current='';
      if(points.length&&!fitted.current){map.current.fitBounds(points,{padding:[20,20],maxZoom:10,animate:false});fitted.current=true;}
    }else fitted.current=false;
  },[fleet,selectedId]);
  useEffect(()=>{
    if(!map.current||!selectedId)return;
    if(lat===undefined||lon===undefined){focused.current='';return;}
    if(focused.current!==String(selectedId)){
      map.current.setView([lat,lon],14,{animate:false});
      focused.current=String(selectedId);
    }else map.current.panTo([lat,lon],{animate:false});
  },[selectedId,lat,lon]);
  function recenter(){
    if(position&&map.current)map.current.setView(position,14,{animate:false});
  }
  return <section className="panel map-panel">
    <div className="panel-heading"><div><h2>{selected?'Ubicación · '+selected.code:'Mapa de flota'}</h2><small>{selected?'Posición registrada del vehículo':'Seleccione un marcador o camión'}</small></div>
      {selectedId&&<div className="row-actions">{position&&<button className="secondary small" onClick={recenter}>Centrar</button>}{onClear&&<button className="secondary small" onClick={onClear}>Toda la flota</button>}</div>}
    </div>
    <div className="fleet-map-frame"><div ref={element} className="fleet-map" role="region" aria-label={selected?'Mapa de '+selected.code:'Mapa de ubicaciones registradas de vehículos'}/>
      {selectedId&&!position&&<div className="map-no-position" role="status">Este vehículo no tiene coordenadas válidas registradas.</div>}
    </div>
    {position&&<small className="map-coordinates">Lat. {lat.toFixed(6)} · Long. {lon.toFixed(6)} · Coordenadas registradas / demo</small>}
    {tileError&&<small role="status">Mapa base no disponible. Las coordenadas y los marcadores registrados siguen disponibles.</small>}
  </section>;
}
