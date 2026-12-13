const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
class Element{
 constructor(id=''){this.dataset={};this.id=id;this.value='';this.style={};this.children=[];this.options=[{},{},{}];this.selectedOptions=[{text:'God Of Blunder 1234'}];this.classList={add(){},toggle(){}};this.open=false;this.scrollTop=0;}
 append(...nodes){this.children.push(...nodes)}replaceChildren(...nodes){this.children=nodes}setAttribute(){}add(option){this.options.push(option)}remove(i){this.options.splice(i,1)}showModal(){this.open=true}close(){this.open=false}querySelector(){return null}scrollIntoView(){}
}
const elements=new Map(),get=id=>{if(!elements.has(id))elements.set(id,new Element(id));return elements.get(id)};
for(const [id,value]of Object.entries({opponent:'human',side:'white',analysisTime:'.15',botTime:'.2',theme:'forest'}))get(id).value=value;
let storage=new Map(),messages=[],ctx,botReply,savedRecord;
const start={fen:'start',turn:'white',pieces:[],legal:['e2e4'],result:'*',san:'Start',uci:null,comment:''};
const mate={...start,turn:'black',legal:[],result:'1-0',termination:'Checkmate',san:'Qh8#',uci:'g7h8',king:'h8'};
const game=()=>({headers:{Result:'*',White:'You',Black:'Bot'},startFen:'start',nodes:[{...start}]});
const sandbox={console,structuredClone,BBState:require('../Web/game-state.js'),Option:class{constructor(text,value){this.text=text;this.value=value;}},localStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v)},confirm:()=>true,setTimeout:()=>1,clearTimeout(){},document:{getElementById:get,createElement:()=>new Element(),createTextNode:t=>t,querySelector:()=>null,addEventListener(){},body:new Element(),activeElement:{tagName:'BODY'}}};
sandbox.window=sandbox;sandbox.webkit={messageHandlers:{native:{postMessage(message){messages.push(message);if(message.action==='new')queueMicrotask(()=>ctx.receive({id:message.id,result:game()}));if(message.action==='move')queueMicrotask(()=>ctx.receive({id:message.id,result:mate}));if(message.action==='bot')botReply=message.id;
if(message.action==='librarySave'){savedRecord=message;queueMicrotask(()=>ctx.receive({id:message.id,result:{id:'saved-1',name:message.name}}));}
if(message.action==='libraryList')queueMicrotask(()=>ctx.receive({id:message.id,result:{games:[{id:'saved-1',name:savedRecord.name,white:'You',black:'Bot',result:'*',plies:savedRecord.moves.length,updated:new Date().toISOString()}]}}));
if(message.action==='libraryGet')queueMicrotask(()=>ctx.receive({id:message.id,result:{game:{headers:savedRecord.headers,startFen:savedRecord.startFen,nodes:[{...start},{...start,turn:'black',uci:'e2e4',san:'e4'}]},entry:{id:'saved-1',name:savedRecord.name},annotations:savedRecord.annotations}}));}}}};
ctx=vm.createContext(sandbox);vm.runInContext(fs.readFileSync(__dirname+'/../Web/app.js','utf8'),ctx);
const tick=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
 await tick();get('opponent').value='blunder';
 await vm.runInContext("live=true; playMove('g7h8')",ctx);
 assert.equal(get('resultDialog').open,true);assert.equal(get('resultTitle').textContent,'You won!');assert.equal(get('resultReason').textContent,'Checkmate');assert.equal(get('resultScore').textContent,'1-0');
 assert.equal(messages.filter(m=>m.action==='bot').length,0);assert.equal(vm.runInContext('ended',ctx),true);assert.equal(get('resign').disabled,true);assert.equal(get('takeback').disabled,false);
 assert.equal(JSON.parse(storage.get('recovery-v1')).headers.Termination,'Checkmate');
 get('resultClose').onclick();vm.runInContext('takeback()',ctx);assert.equal(vm.runInContext('ended',ctx),false);assert.equal(vm.runInContext('game.nodes.length',ctx),1);assert.equal(JSON.parse(storage.get('recovery-v1')).moves.length,0);
 vm.runInContext("game.nodes.push({...game.nodes[0],turn:'black',uci:'e2e4',san:'e4'});index=1;live=true;ended=false;",ctx);
 const search=vm.runInContext('maybeBot()',ctx);await tick();vm.runInContext('navigate(0)',ctx);const priorMoves=messages.filter(m=>m.action==='move').length;
 await ctx.receive({id:botReply,result:{move:'e7e5'}});await search;
 assert.equal(messages.filter(m=>m.action==='move').length,priorMoves);assert.equal(vm.runInContext('game.nodes.length',ctx),2);assert.equal(vm.runInContext('index',ctx),0);
 vm.runInContext("annotations={'1':{label:'Best',cp:25,loss:0,mate:null,pv:'e5'}};openSaveGame();",ctx);
 get('savedGameName').value='Saved study';await vm.runInContext('saveToLibrary()',ctx);
 assert.equal(savedRecord.name,'Saved study');assert.equal(vm.runInContext('libraryId',ctx),'saved-1');assert.equal(vm.runInContext('exported',ctx),true);
 await vm.runInContext('openLibrary()',ctx);assert.equal(get('libraryDialog').open,true);
 await vm.runInContext("loadLibraryGame('saved-1')",ctx);assert.equal(vm.runInContext('annotations[1].label',ctx),'Best');assert.equal(vm.runInContext('live',ctx),false);
 vm.runInContext('showReviewSummary()',ctx);assert.equal(get('summaryDialog').open,true);assert.equal(get('summaryProgress').textContent,'1 of 1 half-moves reviewed');
 console.log('PASS: front-end saves a named game, reopens its analysis, and displays its review summary.');
 console.log('PASS: actual move handler opens checkmate dialog, freezes play, saves recovery, reopens on takeback and rejects stale bot replies.');
})().catch(error=>{console.error(error);process.exit(1)});
