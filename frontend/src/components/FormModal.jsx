import React, {useEffect, useId, useRef} from 'react';
import {createPortal} from 'react-dom';
import './formModal.css';

// El diálogo nativo aísla el fondo y mantiene la navegación por teclado.
export default function FormModal({title, description, children, onClose, busy=false, wide=false}) {
  const dialog = useRef(null);
  const back = useRef(null);
  const state = useRef({onClose,busy});
  const titleId = useId(), descriptionId = useId();
  useEffect(() => { state.current = {onClose,busy}; }, [onClose,busy]);

  function requestClose() {
    if (!state.current.busy) state.current.onClose();
  }

  useEffect(() => {
    const element = dialog.current;
    const previous = document.activeElement;
    const overflow = document.body.style.overflow;
    element.showModal();
    document.body.style.overflow = 'hidden';
    back.current?.focus();
    const handleBack = event => {
      event.preventDefault();
      requestClose();
    };
    window.addEventListener('frio-back', handleBack);
    return () => {
      window.removeEventListener('frio-back', handleBack);
      if (element.open) element.close();
      document.body.style.overflow = overflow;
      if (previous?.isConnected) previous.focus({preventScroll:true});
    };
  }, []);

  return createPortal(
    <dialog ref={dialog} className={'form-modal'+(wide?' form-modal-wide':'')}
      aria-labelledby={titleId} aria-describedby={description?descriptionId:undefined}
      aria-busy={busy} onCancel={event=>{event.preventDefault();requestClose();}}>
      <header className="form-modal-header">
        <button ref={back} type="button" className="secondary form-modal-back"
          disabled={busy} onClick={requestClose}><span aria-hidden="true">←</span> Volver</button>
        <h2 id={titleId}>{title}</h2>
        {description&&<p id={descriptionId}>{description}</p>}
      </header>
      <div className="form-modal-body">{children}</div>
    </dialog>, document.body
  );
}
