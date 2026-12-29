import {Model} from "vosk-browser"

export async function prepare(cancel:AbortSignal){
 const model=new Model(new URL("/english.tar.gz",location.href).href,-1)
 if(cancel.aborted){model.terminate();throw new Error("Cancelled")}
 cancel.addEventListener("abort",()=>model.terminate(),{once:true})
 await new Promise<void>((resolve,reject)=>{
 cancel.addEventListener("abort",()=>reject(new Error("Cancelled")),{once:true})
 model.on("load",m=>m.event==="load"&&m.result?resolve():reject(new Error("Model load failed")))
 model.on("error",()=>reject(new Error("Model unavailable")))
 })
 return async function capture(audio:AudioContext,source:MediaStreamAudioSourceNode,result:(text:string,final:boolean)=>void,fail:()=>void){
 await audio.audioWorklet.addModule("/capture.js")
 if(cancel.aborted)throw new Error("Cancelled")
 const recognizer=new model.KaldiRecognizer(audio.sampleRate)
 const node=new AudioWorkletNode(audio,"vayu-capture",{numberOfOutputs:0})
 recognizer.on("partialresult",m=>{if(m.event==="partialresult"&&m.result.partial)result(m.result.partial,false)})
 recognizer.on("result",m=>{if(m.event==="result")result(m.result.text,true)})
 recognizer.on("error",fail)
 node.port.onmessage=e=>{if(!cancel.aborted)recognizer.acceptWaveformFloat(e.data,audio.sampleRate)}
 source.connect(node)
 return ()=>{source.disconnect(node);recognizer.retrieveFinalResult()}
 }
}
