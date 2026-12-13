/* Pure state helpers shared by the UI and regression tests. GPL-3.0-or-later. */
(function(root){
  const helpers={
    reviewSummary(annotations,total,startTurn='w'){
      const labels=['Best','Excellent','Good','Forced','Inaccuracy','Mistake','Blunder'];
      const result={white:Object.fromEntries(labels.map(l=>[l,0])),black:Object.fromEntries(labels.map(l=>[l,0])),reviewed:0,total,worst:null};
      for(const [key,a] of Object.entries(annotations||{})){
        const index=Number(key);if(!Number.isInteger(index)||index<1||index>total||!labels.includes(a?.label))continue;
        const white=(index-1+(startTurn==='b'?1:0))%2===0;result[white?'white':'black'][a.label]++;result.reviewed++;
        if(Number.isFinite(a.loss)&&a.loss>0&&(!result.worst||a.loss>result.worst.loss))result.worst={index,loss:a.loss,label:a.label};
      }
      return result;
    },
    sprite(symbol,style){
      if(!['classic','mono','wood'].includes(style))style='classic';
      const column='kqbnrp'.indexOf(symbol.toLowerCase());
      if(column<0)throw Error('Unknown chess piece');
      if(style==='classic')return {type:'image',src:'pieces/'+(symbol===symbol.toUpperCase()?'w':'b')+symbol.toLowerCase()+'.svg'};
      const x=[55,403,739,1077,1429,1771][column];
      return {type:'sprite',sheet:'assets/'+style+'-pieces.png',x:100*x/(2172-362),y:symbol===symbol.toUpperCase()?0:100};
    },
    conclusion(position,headers,{atEnd=true,live=false,opponent='human',side='white'}={}){
      const result=position.result!=='*'?position.result:(atEnd?headers.Result:'*');
      if(!result||result==='*')return null;
      const winner=result==='1-0'?'white':result==='0-1'?'black':null;
      const personal=live&&opponent!=='human';
      return {result,winner,title:winner?(personal?(winner===side?'You won!':'You lost'):winner[0].toUpperCase()+winner.slice(1)+' wins'):'Game drawn',
        reason:position.termination||headers.Termination||'Game finished'};
    },
    takebackIndex(nodes,at,{live=false,opponent='human',side='white'}={}){
      let target=Math.max(0,at-1);
      if(live&&opponent!=='human')while(target>0&&nodes[target].turn!==side)target--;
      return target;
    },
    evaluation(a){
      if(a.mate!==null&&a.mate!==undefined)return {short:a.mate<0?'−M'+Math.abs(a.mate):'M'+a.mate,title:a.mate===0?'Checkmate':`${a.mate>0?'White':'Black'} mates in ${Math.abs(a.mate)}`};
      const value=(a.cp>0?'+':'')+(a.cp/100).toFixed(2);
      return {short:value,title:value+' · '+(a.cp>35?'White is ahead':a.cp< -35?'Black is ahead':'Balanced position')};
    }
  };
  if(typeof module!=='undefined')module.exports=helpers;else root.BBState=helpers;
})(typeof window!=='undefined'?window:globalThis);
