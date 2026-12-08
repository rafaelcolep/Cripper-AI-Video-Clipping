import React, {useEffect, useRef, type ReactNode} from 'react';

export default function LibraryDialog({title,children,onCancel}:{title:string;children:ReactNode;onCancel:()=>void}){
 const ref=useRef<HTMLDialogElement>(null);
 useEffect(()=>{const dialog=ref.current;if(!dialog)return;dialog.showModal();return()=>{if(dialog.open)dialog.close()}},[]);
 return <dialog ref={ref} className="library-dialog" aria-labelledby="library-dialog-title" onCancel={e=>{e.preventDefault();onCancel()}}><h2 id="library-dialog-title">{title}</h2>{children}</dialog>;
}
