'use strict';
const $=id=>document.getElementById(id);
const symbols={K:'♔',Q:'♕',R:'♖',B:'♗',N:'♘',P:'♙',k:'♚',q:'♛',r:'♜',b:'♝',n:'♞',p:'♟'};
let sequence=0,pending=new Map(),game=null,games=[],index=0,flipped=false,selected=null,annotations={},analysis={},version=0,botJob=null,reviewJob=null,positionJob=null,autoTimer=null,busyMove=false,live=false,ended=false,customEngines=[],exported=false;
const native=data=>window.webkit.messageHandlers.native.postMessage(data);
function request(action,data={}){const id=++sequence;let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});pending.set(id,{resolve,reject});native({id,action,...data});return {id,promise};}
function status(text,error=false){$('status').textContent=text;$('status').classList.toggle('error',error);}
function cancel(job){if(job)native({action:'cancel',target:job.id});}
function stopJobs(){cancel(botJob);cancel(reviewJob);cancel(positionJob);botJob=reviewJob=positionJob=null;clearTimeout(autoTimer);$('depth').textContent='Stopped';updateButtons();}
function payload(full=false){return {startFen:game.startFen,moves:game.nodes.slice(1,full?undefined:index+1).map(n=>n.uci)};}
window.receive=async message=>{
  if(message.event==='review'){
    if(!reviewJob||message.id!==reviewJob.id)return;
    analysis[message.index]=message.analysis;
    if(message.grade)annotations[message.index]={...message.grade,...message.analysis};
    $('progressFill').style.width=(message.index/(message.total||game.nodes.length-1)*100||0)+'%';
    $('depth').textContent=`Review ${message.index}/${game.nodes.length-1}`;renderMoves();renderAnalysis();return;
  }
  if(message.event==='filePGN'){await importText(message.text);return;}
  if(message.event==='engineFile'){
    status('Checking UCI engine…');
    try{const result=await request('inspect',{engine:message.path}).promise;
      const item={path:message.path,name:result.name};customEngines=customEngines.filter(e=>e.path!==item.path);customEngines.push(item);
      localStorage.setItem('engines',JSON.stringify(customEngines));renderEngines();$('opponent').value=item.path;status(`${item.name} added. Choose your side, then Start game.`);
    }catch(e){status(e.message,true);}return;
  }
  if(message.event==='saved'){exported=true;status('PGN saved.');return;}
  if(message.event==='workerError'){status(message.error,true);for(const p of pending.values())p.reject(Error(message.error));pending.clear();return;}
  const p=pending.get(message.id);if(!p)return;pending.delete(message.id);if(message.error)p.reject(Error(message.error));else p.resolve(message.result);
};
function renderEngines(){const choice=$('opponent').value;while($('opponent').options.length>3)$('opponent').remove(3);for(const engine of customEngines){const option=new Option(engine.name,engine.path);$('opponent').add(option);}$('opponent').value=choice;}
function node(){return game?.nodes[index];}
function render(){if(!game)return;renderBoard();renderMoves();renderAnalysis();renderPlayers();$('positionNumber').textContent=index?`${index} / ${game.nodes.length-1} half-moves`:'Start position';$('gameNames').textContent=`${game.headers.White||'White'} vs ${game.headers.Black||'Black'}`;$('result').textContent=game.headers.Result||node().result;$('first').disabled=$('prev').disabled=index===0;$('next').disabled=$('last').disabled=index===game.nodes.length-1;updateButtons();}
function renderBoard(){const n=node(),board=$('board');board.replaceChildren();const pieces=new Map(n.pieces.map(p=>[p.square,p.symbol]));const legal=selected?n.legal.filter(m=>m.startsWith(selected)):[];const destinations=new Set(legal.map(m=>m.slice(2,4)));const last=n.uci?[n.uci.slice(0,2),n.uci.slice(2,4)]:[];
  for(let row=0;row<8;row++)for(let col=0;col<8;col++){
    const file=flipped?7-col:col,rank=flipped?row:7-row,square=String.fromCharCode(97+file)+(rank+1),piece=pieces.get(square);const cell=document.createElement('button');cell.className='square'+((file+rank)%2===0?' dark':'');cell.dataset.square=square;cell.setAttribute('aria-label',square+(piece?' '+(piece===piece.toUpperCase()?'White ':'Black ')+({k:'king',q:'queen',r:'rook',b:'bishop',n:'knight',p:'pawn'}[piece.toLowerCase()]):''));
    if(last.includes(square))cell.classList.add('last');if(square===selected)cell.classList.add('selected');if(destinations.has(square))cell.classList.add('hint',...(piece?['capture']:[]));if(n.king===square)cell.classList.add('check');
    if(piece){const span=document.createElement('img');span.className='piece';span.alt='';span.draggable=false;span.src='pieces/'+(piece===piece.toUpperCase()?'w':'b')+piece.toLowerCase()+'.svg';cell.append(span);}
    if(row===7){const c=document.createElement('span');c.className='coord';c.textContent=String.fromCharCode(97+file);cell.append(c);}if(col===0){const c=document.createElement('span');c.className='coord rank';c.textContent=rank+1;cell.append(c);}
    cell.onclick=()=>selectSquare(square);board.append(cell);
  }
}
function renderMoves(){const container=$('moves');const scroll=container.scrollTop;container.replaceChildren();let row;const startTurn=game.startFen.split(' ')[1],startNumber=Number(game.startFen.split(' ')[5]);
  for(let i=1;i<game.nodes.length;i++){
    const side=(i-1+(startTurn==='b'?1:0))%2,number=startNumber+Math.floor((i-1+(startTurn==='b'?1:0))/2);
    if(i===1||side===0){row=document.createElement('div');row.className='move-row';const count=document.createElement('span');count.textContent=number+'.';row.append(count);if(i===1&&side===1)row.append(document.createElement('span'));container.append(row);}
    const button=document.createElement('button');button.className='move'+(i===index?' current':'');button.textContent=game.nodes[i].san;button.onclick=()=>navigate(i);
    const a=annotations[i];if(a){const badge=document.createElement('small');badge.className=a.label;badge.textContent=({Best:'★',Excellent:'✓',Good:'•',Forced:'—',Inaccuracy:'?!',Mistake:'?',Blunder:'??'})[a.label];badge.title=a.label;button.append(badge);}row.append(button);
  }
  if(game.nodes.length===1){const text=document.createElement('p');text.className='muted';text.textContent='Your moves will appear here.';container.append(text);}container.scrollTop=scroll;
  const comment=node().comment;$('comment').hidden=!comment;$('comment').textContent=comment||'';
}
function renderAnalysis(){const a=analysis[index],grade=annotations[index];$('annotation').replaceChildren();if(grade){const label=document.createElement('span');label.className='quality '+grade.label;label.textContent=grade.label;$('annotation').append(label,document.createTextNode(grade.explanation));if(grade.best&&grade.best!==node().uci){const better=document.createElement('div');const prev=game.nodes[index-1];const bestLine=analysis[index-1]?.pv?.split(' ')[0]||grade.best;better.textContent='Suggested alternative: '+bestLine;$('annotation').append(better);}}
  else{const text=document.createElement('span');text.className='muted';text.textContent=index===0?'The starting position. Review the game to classify its moves.':'Review this game to classify the move.';$('annotation').append(text);}
  if(a){let value=a.mate!==null&&a.mate!==undefined?'M'+a.mate:(a.cp/100).toFixed(2);if(a.cp>0&&!value.startsWith('M'))value='+'+value;$('scoreHeading').textContent=a.mate!==null&&a.mate!==undefined?(a.mate===0?'Checkmate':`${a.mate>0?'White':'Black'} mates in ${Math.abs(a.mate)}`):value+' · '+(a.cp>35?'White is ahead':a.cp< -35?'Black is ahead':'Balanced position');$('evalText').textContent=value;$('evalFill').style.height=Math.max(3,Math.min(97,50+46*Math.tanh(a.cp/450)))+'%';$('pv').textContent=a.pv||'No continuation · game over';if(!reviewJob)$('depth').textContent='Depth '+a.depth;}
  else{$('scoreHeading').textContent='Find the turning point.';$('evalText').textContent='—';$('evalFill').style.height='50%';$('pv').textContent='—';}
}
function renderPlayers(){const top=flipped?'White':'Black',bottom=flipped?'Black':'White';for(const [where,color]of[['top',top],['bottom',bottom]]){$(where+'Name').textContent=game.headers[color]||color;$(where+'Detail').textContent=color+' pieces';$(where+'Turn').textContent=node().turn===color.toLowerCase()&&node().result==='*'?'● To move':'';}}
function updateButtons(){const reviewing=!!reviewJob;$('review').disabled=reviewing||!!botJob||!game||game.nodes.length<2;$('analyse').disabled=!!positionJob||!!botJob||reviewing;$('stop').disabled=!botJob&&!positionJob&&!reviewJob;$('claim').disabled=!node()?.claimable||ended;$('resign').disabled=ended||!live;}
function humanTurn(){return !live||$('opponent').value==='human'||node().turn===$('side').value;}
async function selectSquare(square){if(!game||busyMove||botJob||ended||node().result!=='*'||!humanTurn())return;
  if(selected===square){selected=null;renderBoard();return;}
  const candidates=selected?node().legal.filter(m=>m.startsWith(selected+square)):[];
  if(candidates.length){let uci=candidates[0];if(candidates.length>1){const choice=await promotion(node().turn);if(!choice)return;uci=candidates.find(m=>m.endsWith(choice));}await playMove(uci);return;}
  const piece=node().pieces.find(p=>p.square===square);selected=piece&&((piece.symbol===piece.symbol.toUpperCase())===(node().turn==='white'))?square:null;renderBoard();
}
function promotion(turn){return new Promise(resolve=>{const dialog=$('promotionDialog');$('promotionChoices').replaceChildren();for(const piece of ['q','r','b','n']){const b=document.createElement('button');b.textContent=symbols[turn==='white'?piece.toUpperCase():piece];b.onclick=()=>{dialog.close();resolve(piece);};$('promotionChoices').append(b);}dialog.oncancel=()=>resolve(null);dialog.showModal();});}
async function playMove(move,fromBot=false){if(busyMove)return;if(index<game.nodes.length-1&&!confirm('Play a new continuation? Moves after this position will be replaced.'))return;
  busyMove=true;cancel(positionJob);cancel(reviewJob);positionJob=reviewJob=null;clearTimeout(autoTimer);const snapshot=version;
  try{const result=await request('move',{...payload(),move}).promise;if(snapshot!==version)return;game.nodes=game.nodes.slice(0,index+1);game.nodes.push(result);exported=false;index++;version++;selected=null;ended=result.result!=='*';game.headers.Result=result.result;for(const key of Object.keys(annotations))if(Number(key)>=index)delete annotations[key];for(const key of Object.keys(analysis))if(Number(key)>=index)delete analysis[key];render();status(ended?`${result.termination} · ${result.result}`:`${result.san} · ${result.turn} to move`);}
  catch(e){status(e.message,true);}finally{busyMove=false;}
  if(!fromBot)maybeBot();else scheduleAnalysis();
}
function navigate(i){if(!game)return;index=Math.max(0,Math.min(game.nodes.length-1,i));selected=null;render();$('moves').querySelector('.current')?.scrollIntoView({block:'nearest'});scheduleAnalysis();}
function scheduleAnalysis(){clearTimeout(autoTimer);if($('autoAnalysis').checked&&!reviewJob&&!botJob)autoTimer=setTimeout(analysePosition,300);}
async function analysePosition(){if(!game||botJob||reviewJob)return;cancel(positionJob);const v=version,i=index,job=request('analyse',{...payload(),seconds:Number($('analysisTime').value),classifyLast:index>0&&!annotations[index]});positionJob=job;$('depth').textContent='Thinking…';updateButtons();try{const result=await job.promise;if(positionJob!==job||v!==version)return;analysis[i]=result;if(result.grade){annotations[i]={...result.grade,...result};analysis[i-1]=result.previous;renderMoves();}if(index===i)renderAnalysis();status('Position analysed with Stockfish.');}catch(e){if(positionJob===job)status(e.message,true);}finally{if(positionJob===job){positionJob=null;updateButtons();}}}
async function reviewGame(){if(!game||reviewJob||botJob)return;cancel(positionJob);positionJob=null;clearTimeout(autoTimer);const job=request('review',{...payload(true),seconds:Number($('analysisTime').value)});reviewJob=job;annotations={};analysis={};$('progressFill').style.width='0%';updateButtons();status('Reviewing every main-line position with Stockfish…');try{const result=await job.promise;if(reviewJob!==job)return;status(result.cancelled?'Review stopped.':`Review complete · ${result.reviewed} moves analysed.`);}catch(e){if(reviewJob===job)status(e.message,true);}finally{if(reviewJob===job){reviewJob=null;render();}}}
async function maybeBot(){if(!live||ended||$('opponent').value==='human'||humanTurn()||index!==game.nodes.length-1){scheduleAnalysis();return;}cancel(positionJob);positionJob=null;clearTimeout(autoTimer);const v=version,job=request('bot',{...payload(),engine:$('opponent').value,seconds:Number($('botTime').value)});botJob=job;updateButtons();status('Opponent is thinking…');try{const result=await job.promise;if(botJob!==job||v!==version)return;botJob=null;if(result.move)await playMove(result.move,true);}catch(e){if(botJob===job)status(e.message,true);}finally{if(botJob===job)botJob=null;updateButtons();}}
async function newGame(){if(game&&game.nodes.length>1&&!confirm('Start a new game? Export PGN first to keep this game.'))return;stopJobs();version++;const v=version;try{const result=await request('new').promise;if(v!==version)return;game=result;games=[];$('gameSelect').hidden=true;annotations={};analysis={};exported=false;index=0;selected=null;ended=false;live=true;flipped=$('side').value==='black';game.headers.White=$('opponent').value==='human'||$('side').value==='white'?'You · White':$('opponent').selectedOptions[0].text;game.headers.Black=$('opponent').value==='human'?'Local player · Black':$('side').value==='black'?'You · Black':$('opponent').selectedOptions[0].text;game.headers.Event='Blunderboard local game';$('gameTitle').textContent='CURRENT GAME';render();status('New game · White to move.');maybeBot();}catch(e){status(e.message,true);}}
async function importText(text){if(game?.nodes.length>1&&!confirm('Replace the current game with this PGN? Export first to keep it.'))return;stopJobs();version++;const v=version;status('Reading PGN…');try{const result=await request('import',{text}).promise;if(v!==version)return;games=result.games;$('gameSelect').replaceChildren();games.forEach((g,i)=>$('gameSelect').add(new Option(`${i+1}. ${g.headers.White||'?'} — ${g.headers.Black||'?'} (${g.headers.Result||'*'})`,i)));$('gameSelect').hidden=games.length===1;loadGame(0);$('pgnDialog').close();status(`Loaded ${games.length} game${games.length===1?'':'s'}. Main-line review ready.`);}catch(e){status(e.message,true);}}
function loadGame(i){stopJobs();version++;game=structuredClone(games[i]);exported=false;index=0;selected=null;annotations={};analysis={};live=false;ended=false;$('gameTitle').textContent='PGN GAME';render();scheduleAnalysis();}
async function savePGN(){if(!game)return;try{const result=await request('export',{...payload(true),headers:game.headers,annotations}).promise;native({action:'savePGN',text:result.text});}catch(e){status(e.message,true);}}
$('start').onclick=$('newGame').onclick=newGame;$('openPGN').onclick=()=>native({action:'openPGN'});$('pastePGN').onclick=()=>$('pgnDialog').showModal();$('cancelPGN').onclick=()=>$('pgnDialog').close();$('importPGN').onclick=()=>importText($('pgnInput').value);$('savePGN').onclick=savePGN;$('addEngine').onclick=()=>native({action:'chooseEngine'});$('flip').onclick=()=>{flipped=!flipped;renderBoard();renderPlayers();};$('first').onclick=()=>navigate(0);$('prev').onclick=()=>navigate(index-1);$('next').onclick=()=>navigate(index+1);$('last').onclick=()=>navigate(game.nodes.length-1);$('analyse').onclick=analysePosition;$('review').onclick=reviewGame;$('stop').onclick=()=>{stopJobs();status('Stopped. Completed analysis is kept.');};$('gameSelect').onchange=()=>loadGame(Number($('gameSelect').value));$('theme').onchange=()=>{document.body.className=$('theme').value;localStorage.setItem('theme',$('theme').value);};$('autoAnalysis').onchange=()=>{if($('autoAnalysis').checked)scheduleAnalysis();else{clearTimeout(autoTimer);cancel(positionJob);positionJob=null;updateButtons();}};
$('resign').onclick=()=>{if(!live||ended||!confirm('Resign this game?'))return;stopJobs();ended=true;game.headers.Result=$('side').value==='white'?'0-1':'1-0';if($('opponent').value==='human')game.headers.Result=node().turn==='white'?'0-1':'1-0';render();status('Game ended by resignation · '+game.headers.Result);};$('claim').onclick=()=>{if(!node().claimable)return;stopJobs();ended=true;game.headers.Result='1/2-1/2';render();status('Draw claimed · 1/2-1/2');};
// Changing setup never silently changes the opponent in an active game.
for(const id of ['opponent','side'])$(id).onchange=()=>{if(live){live=false;stopJobs();status('Setup changed. Press Start game to play the selected opponent.');}};
document.addEventListener('keydown',e=>{if(['INPUT','TEXTAREA','SELECT'].includes(document.activeElement.tagName)||document.querySelector('dialog[open]'))return;if(e.key==='ArrowLeft'){e.preventDefault();navigate(index-1);}if(e.key==='ArrowRight'){e.preventDefault();navigate(index+1);}if(e.key==='Escape'){selected=null;renderBoard();}});
try{customEngines=JSON.parse(localStorage.getItem('engines')||'[]').filter(e=>typeof e.path==='string'&&typeof e.name==='string');const theme=localStorage.getItem('theme');if(['forest','slate','walnut'].includes(theme)){$('theme').value=theme;document.body.className=theme;}}catch{}renderEngines();native({action:'ready'});newGame();

window.hasUnsavedGame=()=>Boolean(game&&game.nodes.length>1&&!exported);
