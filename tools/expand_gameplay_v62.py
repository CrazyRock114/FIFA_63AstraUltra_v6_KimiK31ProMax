#!/usr/bin/env python3
from pathlib import Path

from build_commentary import GAME


def replace_once(source, old, new):
    count = source.count(old)
    if count != 1:
        raise RuntimeError(f"Expected one match, found {count}: {old[:120]}")
    return source.replace(old, new, 1)


def between(source, start, end, replacement):
    a = source.index(start)
    b = source.index(end, a)
    return source[:a] + replacement + source[b:]


def main():
    s = GAME.read_text(encoding="utf-8")

    s = replace_once(s, 'px={basic:', 'px={basic:')
    s = replace_once(s, 'curve:{time:.61,entry:2.55,exit:8.4,cut:2.14,fake:.22,cost:.074,label:"\\u5185\\u5207\\u53D8\\u5411",shot:"\\u5F27\\u7EBF\\u515C\\u5C04"}}', 'curve:{time:.61,entry:2.55,exit:8.4,cut:2.14,fake:.22,cost:.074,label:"\\u5185\\u5207\\u53D8\\u5411",shot:"\\u5F27\\u7EBF\\u515C\\u5C04"},roulette:{time:.72,entry:2.2,exit:7.1,cut:2.45,fake:.28,cost:.1,label:"\\u65CB\\u8F6C\\u8FC7\\u4EBA"},drag:{time:.59,entry:2.7,exit:7.7,cut:1.12,fake:.5,cost:.07,label:"\\u62D6\\u7403\\u53D8\\u5411"},body:{time:.53,entry:3.1,exit:7.2,cut:.72,fake:1.08,cost:.05,label:"\\u8EAB\\u4F53\\u6643\\u52A8"}}')
    s = replace_once(s, 'signature:{7:"silk",8:"curve",9:"power",10:"flash"}[i]||""', 'signature:{1:"drag",2:"body",3:"roulette",4:"curve",5:"power",6:"flash",7:"silk",8:"roulette",9:"power",10:"flash"}[i]||""')
    s = replace_once(s, 'function IS(N,q,V){let{p:A,root:x,body:i,head:s,limbs:o}=N,t=1-A.trick,', '''function IS(N,q,V){if(["roulette","drag","body"].includes(V)){let{p:A,root:x,body:i,head:s,limbs:o}=N,t=1-A.trick,M=A.trickSide||1,U=yA(0,.144,t)*yA(1,.787,t),E=iA(dA*t),K=iA(dA*2*t),R=V==="roulette",D=V==="drag",B=V==="body";jI(N,U,.936-(R?.15:D?.09:.035)*E,D?-.12*K:0);R&&(x.rotation.y+=2*dA*t*M);i.rotation.x=xN(i.rotation.x,.16+(D?.2:B?.12:.08)*E,U);i.rotation.y=xN(i.rotation.y,R?M*.4*K:B?M*.73*K:M*.16*K,U);i.rotation.z=xN(i.rotation.z,B?M*.64*K:D?M*.18*K:M*.23*K,U);s.rotation.set(xN(s.rotation.x,.08,U),xN(s.rotation.y,M*.24*K,U),xN(s.rotation.z,-M*.22*K,U));for(let m of o){let h=m.side,c=R?iA(2*dA*(t+(h<0?.2:0))):D?iA(dA*(t+(h===M?.12:0))):iA(2*dA*t);wl(m,U,x,h*(R?.24:D?.29:.19),.09+.12*E,-.12+.52*c,h*.16);q(N,h,U,h*(.43+.12*E),-.24+.1*K,.09-.18*K,h,-.86,-.538)}return}let{p:A,root:x,body:i,head:s,limbs:o}=N,t=1-A.trick,''')

    s = replace_once(s, 'function fl(N,q,V){q.kind==="fall"?lS(N,q,V):["pickup","carry","raise","place","receive","throw"].includes(q.kind)?KS(N,q,V):ES(N,q,V)}', '''function HS(N,q,V){let t=EU(q.t/(q.duration||.42)),p=iA(dA*t);N.body.rotation.x+=.13*p;N.head.rotation.x-=.08*p;for(let side of[-1,1])V(N,side,p,side*.18,.34,.24,side,-.62,-.72)}function fl(N,q,V){q.kind==="fall"?lS(N,q,V):q.kind==="push"?HS(N,q,V):["pickup","carry","raise","place","receive","throw"].includes(q.kind)?KS(N,q,V):ES(N,q,V)}''')

    s = replace_once(s, 'this._foul(x,V,m?"serious":h?"reckless":"careless",o<1.76);return', 'let hand=!t&&U<1.25&&Math.random()<.22;hand&&(x.kick=0,F0(x,"push",0,.42,.6));this._foul(x,V,m?"serious":h?"reckless":"careless",o<1.76);return')

    s = replace_once(s, 'this.shotCredit=null,this.flight=null,this.owner=this.lastTouch=q', 'this.shotCredit=null,this._startReceive(q,A),this.flight=null,this.owner=this.lastTouch=q')
    s = replace_once(s, '_kick(q,V,A,x,i,s,o=null,t=""){if(this.owner!==q||q.sentOff||q.slide>0||q.stun>0)return;', '_kick(q,V,A,x,i,s,o=null,t=""){if(this.owner!==q||q.sentOff||q.slide>0||q.stun>0||q.receive)return;')

    s = replace_once(s, 'let i=.62+BV(V.vx,V.vz)*(.025+.017*s0(V.stride))', '''if(V.receive){let R=V.receive,t=EU(R.time/R.duration),p=t*t*(3-2*t),F=R.from,l=R.kind==="turn"?.72:.48,h=R.kind==="chest"?1.15:R.kind==="head"?1.58:R.kind==="cushion"?.4:.15;A.x=F.x+(V.x+V.fx*l-F.x)*p,A.z=F.z+(V.z+V.fz*l-F.z)*p,A.y=F.y+(TV-F.y)*p+iA(p*Math.PI)*h,A.vx=V.vx,A.vz=V.vz,A.vy=0;return}let i=.62+BV(V.vx,V.vz)*(.025+.017*s0(V.stride))''')

    s = replace_once(s, 'xC={_goalie(N){return this.teams[N].find(TA)}', '''xC={_startReceive(q,A=this.flight){if(!A||A.shot||this.hands||!q.index||q.actingKeeper)return;let B=this.ball,s=Math.hypot(B.vx,B.vz,B.vy),d=B.vx*q.fx+B.vz*q.fz,w=Math.abs(B.vx*q.fz-B.vz*q.fx),k=B.y>1.42?"head":B.y>.58?"chest":d>3&&w>2.1?"turn":s>11?"cushion":"foot";q.receive={kind:k,time:0,duration:{head:.34,chest:.42,turn:.38,cushion:.28,foot:.18}[k],from:{x:B.x,y:B.y,z:B.z}}},_receive(q,V){let R=q.receive;if(!R)return;R.time+=V;if(R.kind==="turn")this._steer(q,-q.fz,q.fx,2.35,V);else this._steer(q,0,0,0,V);if(R.time>=R.duration){q.receive=null,this.think=Math.max(this.think,.08)}},_injure(q,V,A){if(q.injured||this.medicalPending)return;let x=(A==="serious"?.24:A==="reckless"?.11:.025)+(1-q.stamina)*.12;if(Math.random()>x)return;q.injured=!0,q.limp=A==="serious"?.48:A==="reckless"?.32:.18,q.stamina=Math.max(.12,q.stamina-.16),q.energy=Math.max(.15,q.energy-.2),this.medicalPending=q,this.onEvent("injury",{team:q.team,player:q,offender:V,severity:A,label:"Injury"})},_completeTreatment(q){if(q.treated)return;q.treated=!0,q.stage="exit";let V=q.player;V.injured=!1,V.limp=Math.min(V.limp||0,.08),V.stamina=Math.min(1,V.stamina+.12),V.energy=Math.min(1,V.energy+.18),this.onEvent("treatment",{team:V.team,player:V,label:"Treatment complete"})},_goalie(N){return this.teams[N].find(TA)}''')

    s = replace_once(s, '_recordFollow(){let N=this.recordTail;if(N){if(N.frames.length>N.impact+53||!["play","stoppage","goal"].includes(this.phase)){this.recordTail=null;return}N.frames.push(Na(this))}}', '''_recordFollow(){let N=this.recordTail;if(N){if(N.frames.length>N.impact+53||!["play","stoppage","goal"].includes(this.phase)){this.recordTail=null,N.reason==="Highlight"&&(N.readyAt=this.clock+.35,this.highlightTail=N);return}N.frames.push(Na(this))}if(this.highlightTail&&!this.foulReplay&&this.clock>=this.highlightTail.readyAt&&["ready","restart","stoppage"].includes(this.phase)){let q=this.highlightTail;this.highlightTail=null,this.showIncident(q)}}''')
    s = replace_once(s, 'showIncident(N,q=!1){if(this.foulReplay||!N||N.frames.length<2)return!1;let V=this.players.map(A=>({...A}));this.foulReplay={clip:N,manual:q,before:V,ball:{...this.ball},time:0,index:0,speed:.75,hold:.27,progress:0};', 'showIncident(N,q=!1){if(this.foulReplay||!N||N.frames.length<2)return!1;let V=this.players.map(A=>({...A})),L=performance.now()+500;this.foulReplay={clip:N,manual:q,before:V,ball:{...this.ball},time:0,index:0,speed:.75,hold:.27,progress:0,inputLockUntil:L};document.querySelector(".varHeader b").textContent=N.reason==="Highlight"?"HIGHLIGHT":"VAR",document.querySelector(".varHeader span").textContent=N.reason==="Highlight"?"精彩镜头":"犯规回放",zV("closeVar").disabled=!0,setTimeout(()=>{this.foulReplay?.inputLockUntil===L&&(zV("closeVar").disabled=!1)},500);')
    s = replace_once(s, 'q.index>=A){this.closeIncident();return}', 'q.index>=A){this.closeIncident(!0);return}')
    s = replace_once(s, 'closeIncident(){let N=this.foulReplay;if(N){', 'closeIncident(q=!1){let N=this.foulReplay;if(N){if(!q&&performance.now()<(N.inputLockUntil||0))return;')
    s = replace_once(s, 'this.foulReplay&&this.closeIncident();for(', 'this.foulReplay&&this.closeIncident(!0);for(')

    s = replace_once(s, 'this.flight=null,this.onEvent("frameHit"', 'this.flight=null,this._highlight(A?.kicker||this.shotCredit),this.onEvent("frameHit"')
    s = replace_once(s, 'this.stats[I].saves++,this.onEvent("save"', 'this.stats[I].saves++,this._highlight(t),this.onEvent("save"')
    s = replace_once(s, 'this._restart(A,"Goal kick",ZV(q.x)*46.2,uq(q.z,-7.4,7.4))', 'this._highlight(this.shotCredit),this._restart(A,"Goal kick",ZV(q.x)*46.2,uq(q.z,-7.4,7.4))')

    s = replace_once(s, 'xC={_startReceive', 'xC={_highlight(N){if(!N||this.foulReplay||this.recordTail||this.phase!=="play")return;this._contact(N,null,"Highlight",!1,this.ball.x,this.ball.z)},_startReceive')

    s = replace_once(s, 'this.onEvent("foul",{team:N.team,player:N,victim:q,label:m,penalty:t,dogso:l,severity:V,x:s,z:o,clip:h});let S=', 'this.onEvent("foul",{team:N.team,player:N,victim:q,label:m,penalty:t,dogso:l,severity:V,x:s,z:o,clip:h});this._injure(q,N,V);let S=')
    s = replace_once(s, '_whistle(N){this.advantage=null,N.before=Va(this)', '_whistle(N){this.advantage=null,this.medicalPending&&(this.medicalCase={player:this.medicalPending,stage:"enter",time:0,treated:!1},this.medicalPending=null),N.before=Va(this)')
    s = replace_once(s, 'finishStop(){let N=this.stop;if(N){', 'finishStop(){let N=this.stop;if(N){if(this.medicalCase&&!this.medicalCase.treated){N.duration=Math.max(N.duration,N.t+.1);return}')
    s = replace_once(s, '_prepare(q){this.setRuns=null,this.stop=this.recording=this.recordTail=this.foulReplay=null,', '_prepare(q){this.medicalCase=null,this.buffer2=null,this.setRuns=null,this.stop=this.recording=this.recordTail=this.foulReplay=null,')

    s = replace_once(s, 'x*=(1+aN(q,"pace")*.129)*(.79+.21*q.energy),q.hasBall', 'x*=(1+aN(q,"pace")*.129)*(.79+.21*q.energy),x*=1-Math.min(.42,q.limp||0),q.hasBall')
    s = replace_once(s, 'let{p:V,body:A,root:x,head:i}=N,s=V.signature;', 'let{p:V,body:A,root:x,head:i}=N,s=V.signature;if(V.limp>0){let l=Math.min(.6,V.limp);A.rotation.x+=.1*l,A.rotation.z+=.08*l*Math.sin(2*dA*N.phase);i.rotation.x+=.15*l;N.mouth.scale.y+=.35*l;N.limbs[0].thigh.rotation.x+=.2*l*Math.max(0,Math.sin(2*dA*N.phase));N.limbs[0].calf.rotation.x+=.26*l}')

    s = replace_once(s, 'function LA(N,q,V,A=null)', '''function XR(N,q){let R=q.receive;if(!R)return;let t=EU(R.time/R.duration),p=iA(t*dA),kind=R.kind;N.body.rotation.x+=kind==="chest"?-.19*p:kind==="head"?.12*p:.08*p;N.head.rotation.x+=kind==="head"?-.18*p:.06*p;if(kind==="turn")N.body.rotation.y+=.38*p;for(let side of[-1,1])FV(N,side,.45*p,side*.21,.18,.17,side,-.7,-.52);if(kind==="cushion"||kind==="foot"){let limb=N.limbs.find(l=>l.side===(q.trickSide||1))||N.limbs[0];wl(limb,.7,0,.24,.16,.3+.28*p,sideSafe(q),0)}function sideSafe(q){return q.trickSide||1}}function LA(N,q,V,A=null)''')
    s = replace_once(s, 'a.incident?fl(l,a.incident,FV):a.hasBall', 'a.receive?XR(l,a):a.incident?fl(l,a.incident,FV):a.hasBall')

    s = replace_once(s, 'x=LA(N,A,[V]),i=new gV', 'x=LA(N,A,[V]);let medic={team:0,index:4,official:!0,medic:!0,appearance:0,number:0,name:"\\u961F\\u533B",x:0,z:39,fx:0,fz:-1,vx:0,vz:0},medicView=LA(N,[medic],[{id:"MEDIC",ink:"#173040",trim:"#ef3648",shirt:"#f5f8fa",shorts:"#173040",socks:"#f5f8fa"}]);A.push(medic),x.actors.push(medicView.actors[0]);let i=new gV')
    s = replace_once(s, 'x(C,p);for(let Z=0;Z<3;Z++)t[Z].position.set', '''let medical=q.medicalCase;medicView.actors[0].rig.visible=!!medical;if(medical){let patient=medical.player;if(medical.stage==="exit"){K(medic,0,39,5.4,C,!1),Math.abs(medic.z)>38.7&&(q.medicalCase=null)}else{K(medic,patient.x+1.1,patient.z+1.1,5.6,C,!1),_r(medic,patient.x,patient.z);if(Math.hypot(medic.x-patient.x-1.1,medic.z-patient.z-1.1)<.22){medical.stage==="enter"&&(medical.stage="treat",F0(medicView.actors[0],"pickup",0,1.8)),medical.time+=C,medical.time>=1.8&&q._completeTreatment(medical)}}}x(C,p);for(let Z=0;Z<3;Z++)t[Z].position.set''')

    s = replace_once(s, 'pV={home:0,away:1,mode:"knockout",', 'pV={home:0,away:1,mode:"knockout",control:"single",')
    s = replace_once(s, '+Ss("minutes","\\u5E38\\u89C4\\u65F6\\u95F4"', '+Ss("control","\\u64CD\\u63A7\\u6A21\\u5F0F",["single","auto","versus"],["\\u5355\\u4EBA","AI \\u6258\\u7BA1","\\u53CC\\u4EBA\\u5BF9\\u6218"])+Ss("minutes","\\u5E38\\u89C4\\u65F6\\u95F4"')
    s = replace_once(s, 'oq=new VK({...N,onEvent:Qe}),pN&&jr', 'oq=new VK({...N,onEvent:Qe}),oq.controlMode=pV.control||"single",pN&&jr')
    s = replace_once(s, 'M0.draw(0,0),CC(),iN.level(!0)', 'M0.draw(0,0),CC(),iN.level(!0),pV.control==="versus"&&!Array.from(navigator.getGamepads?.()||[]).some(A=>A?.connected)?rA("\\u53CC\\u4EBA\\u6A21\\u5F0F\\u5F53\\u524D\\u6CA1\\u6709\\u68C0\\u6D4B\\u5230\\u624B\\u67C4\\uFF0C\\u7B2C\\u4E8C\\u65B9\\u7531 AI \\u6258\\u7BA1"):pV.control==="auto"&&rA("AI \\u6258\\u7BA1\\u5DF2\\u5F00\\u542F")')

    s = replace_once(s, 'HA=!1,Gx=0,Ui=0,Ki=0,Ea=!1,Ws=null,NK=[],Gs=0,es=0,tK=!1,MK=0', 'HA=!1,Gx=0,Ui=0,Ki=0,Ea=!1,Ws=null,NK=[],Gs=0,es=0,tK=!1,H2=!1,G2=0,R2={},PX=[0,0],PZ=[0,0],PS=[!1,!1],PB=[],PC=0,MK=0')
    s = replace_once(s, 'function t0(){mx={},Rs={},HA=!1,Gx=0,Ea=!1,Ws=null,st=!1,', 'function t0(){mx={},Rs={},R2={},HA=!1,H2=!1,Gx=0,G2=0,PX=[0,0],PZ=[0,0],PS=[!1,!1],Ea=!1,Ws=null,st=!1,')

    s = between(s, 'function ot(N,q){', 'function QC(){', '''function ot(N,q,Z=0){if(!(YN||GV||b0||!oq)){if(oq.foulReplay){q&&N==="pass"&&oq.closeIncident();return}if(oq.phase==="stoppage"){q&&Js&&N==="pass"&&gs();return}if(oq.phase!=="review"){if(oq.phase==="goal"){q&&(N==="shoot"||N==="pass")&&gs();return}if(N==="sprint"){Z?PS[1]=q:Ea=q;return}let R=Z?R2:Rs,H=Z?H2:HA;if(N==="shoot"){if(q){Z?H2=!0:HA=!0}else if(H){R.shoot=!0,R.charge=Z?G2:Gx,Z?(H2=!1,G2=0):(HA=!1,Gx=0)}}else q&&(R[N]=!0)}}}''')

    s = between(s, 'function Ee(){', 'function rC(){', '''function Ee(){if(XV.active)return;let pads=[];try{pads=Array.from(navigator.getGamepads?.()||[]).filter(A=>A?.connected)}catch{}Js=!!pads.length,PC=pads.length;if(!pads.length){Gs=es=0,tK=!1,NK=[],PX=[0,0],PZ=[0,0],PS=[!1,!1],PB=[];return}for(let pad of pads){let previous=PB[pad.index]||[],q=A=>!!pad.buttons[A]?.pressed,edge=A=>q(A)&&!previous[A];if(!b0&&GV!=="squad"){if(oq?.foulReplay){edge(0)||edge(1)?oq.closeIncident():edge(9)?oq.foulReplay.paused=!oq.foulReplay.paused:edge(3)&&(oq.foulReplay.angle=oq.foulReplay.angle?0:1)}else if(edge(9)){YN&&!GV?ai():QC()}else if(GV){edge(1)&&Qi(),edge(0)&&document.querySelector("#content .hot")?.click()}else if(YN){edge(0)&&ai()}else{let mode=oq.controlMode||"single",team=mode==="versus"?pads.length>1?pad===pads[0]?0:1:1:0;["pass","shoot","tackle","through","switch","skill"].forEach((x,i)=>{q(i)!==!!previous[i]&&ot(x,q(i),team)});let x=(q(15)?1:0)-(q(14)?1:0)||pad.axes[0]||0,z=(q(13)?1:0)-(q(12)?1:0)||pad.axes[1]||0;Math.hypot(x,z)<.2&&(x=z=0);PX[team]=x,PZ[team]=z,PS[team]=q(7);if(!team)Gs=x,es=z,tK=q(7)}}PB[pad.index]=pad.buttons.map(A=>A.pressed)}}''')

    s = between(s, 'function ae(N){', 'function Qe(N,q){', '''function ae(N){let mode=oq.controlMode||"single",q=(s,o)=>mx[s]||mx[o]?1:0,K=q("KeyD","ArrowRight")-q("KeyA","ArrowLeft")+Ui,B=q("KeyS","ArrowDown")-q("KeyW","ArrowUp")+Ki,J=mode==="versus"&&PC>1?PX[0]:mode==="single"?PX[0]:0,V=K+J,A=B+(mode==="versus"&&PC>1?PZ[0]:mode==="single"?PZ[0]:0),x=Math.max(1,Math.hypot(V,A)),W={x:mode==="versus"?PX[1]*oq.ends:0,z:mode==="versus"?PZ[1]*oq.ends:0,axis:mode==="versus"?PX[1]||PZ[1]:0,sprint:mode==="versus"&&PS[1],connected:mode==="versus"&&PC>0,...R2};HA&&(Gx=Math.min(1,Gx+N*1.46)),H2&&(G2=Math.min(1,G2+N*1.46));let i={x:V/x*oq.ends,z:A/x*oq.ends,axis:Math.abs(V)>Math.abs(A)?V:A,sprint:!!(mx.ShiftLeft||mx.ShiftRight||Ea||(mode==="single"?PS[0]:PC>1&&PS[0])),...Rs};Rs={},R2={};if(oq.phase==="ready"){At+=N;let primary=V||A||HA||i.shoot||i.pass||i.through||st,secondary=W.x||W.z||H2||W.shoot||W.pass||W.through,can=oq.restartTeam===1?mode==="versus"&&PC>0?secondary:At>1.2:mode==="auto"?At>1.2:primary;if(can){oq.opening=0,oq.kickoff(oq.restartTeam===1?W:i),i.pass=i.through=i.shoot=!1,st=!1,iN.fx("whistle")}}else At=0;pN&&Or(oq,N),oq.step(N,i,W);if(!oq.foulReplay){is(oq),HN.capture(oq);for(let s of oq.players){s.charge=0;if(s===oq.selected&&HA&&(s.hasBall||oq.phase==="shootout"&&!oq.shootout.team))s.charge=Gx;else if(mode==="versus"&&s===oq.opponent&&H2&&(s.hasBall||oq.phase==="shootout"))s.charge=G2}}}''')

    s = between(s, '_input(q,V){', 'step(q,V={}){if(this.foulReplay)', '''_input(q,V,team=0){let A=team?this.opponent:this.selected,B=team?"buffer2":"buffer",D=team?"skillDown2":"skillDown";this[B]&&(this[B].time-=V,this[B].time<=0&&(this[B]=null));let x=q.skill&&!this[D];if(this[D]=!!q.skill,A.hasBall){if(this.hands===A&&oC(A)){(q.pass||q.through||q.shoot)&&(this[B]={...q,time:1.42});return}if(x&&!q.shoot&&!q.pass&&!q.through&&this._skill(A,q))return;if((!A.index||A.actingKeeper)&&this.hold>(this.hands?4.3:1.65)&&!q.sprint&&!q.pass&&!q.shoot&&!q.through){this._kick(A,!1,!1,1,0,0);return}let i=q.pass||q.through||q.shoot?q:this[B];i&&(this._kick(A,!!i.shoot,!!i.through,i.x||0,i.z||0,uq(i.charge??.48,0,1)),this[B]=null)}else this.flight?.receiver?.team===team&&(q.shoot||q.pass||q.through)?this[B]={...q,time:this.flight?.aerial&&q.shoot?.79:.32}:this.lastTeam===team&&(q.pass||q.tackle||q.through)&&this._duel(A,!!q.tackle)}''')

    s = s.replace('step(q,V={}){if(this.foulReplay){this._watch(q);return}', 'step(q,V={},W=null){if(this.foulReplay){this._watch(q);return}', 1)
    s = replace_once(s, 'this._advance(q,V),this.recordTail&&this._recordFollow()', 'this._advance(q,V,W),this._recordFollow()')
    s = replace_once(s, '_advance(q,V={}){', '_advance(q,V={},W=null){')
    s = replace_once(s, 'if(this.phase==="restart"){this._takeRestart(q,V);return}', 'if(this.phase==="restart"){let R=this.owner?.team===1&&W?W:V;this.controlMode==="auto"&&this.owner?.team===0&&this.phaseTime>1.25&&(R={pass:!0});this._takeRestart(q,R);return}')
    s = replace_once(s, 'this._select(V),this._input(V,q);for(let A of this.players)', 'this._select(V),this.controlMode!=="auto"&&this._input(V,q,0),W?.connected&&this._input(W,q,1);for(let A of this.players)')
    s = replace_once(s, 'else if(A.hasBall&&A.trick>0)this._moveSkill(A,q);else if(A.follow>0){', 'else if(A.receive)this._receive(A,q);else if(A.hasBall&&A.trick>0)this._moveSkill(A,q);else if(A.follow>0){')
    s = replace_once(s, 'else A===this.selected?this._user(A,q,V):A.hasBall?this._cpu(A,q):!A.index||A.actingKeeper?this._keeper(A,q):this._support(A,q);', 'else if(A===this.selected)this.controlMode==="auto"?(A.hasBall?this._cpu(A,q):this._support(A,q)):this._user(A,q,V);else if(A===this.opponent&&this.controlMode==="versus"&&W?.connected)this._user(A,q,W);else A.hasBall?this._cpu(A,q):!A.index||A.actingKeeper?this._keeper(A,q):this._support(A,q);')
    s = replace_once(s, 'K=q===this.selected,l=q.hasBall', 'K=q===this.selected||q===this.opponent&&this.controlMode==="versus",l=q.hasBall')
    s = replace_once(s, 'step(q,V={}){if(this.foulReplay){this._watch(q);return}if(this.phase==="break"', 'step(q,V={},W=null){if(this.foulReplay){this._watch(q);return}if(this.phase==="break"')
    s = replace_once(s, 'super.step(q,V),this.phase!=="fulltime"', 'super.step(q,V,W),this.phase!=="fulltime"')

    s = replace_once(s, 'switch(V&&(Gq("event").innerHTML=V,UK=H0+(N==="save"?1.2:2.5)),N){case"goal":', 'switch(V&&(Gq("event").innerHTML=V,UK=H0+(N==="save"?1.2:2.5)),N){case"injury":Gq("event").textContent=q.player.name+" \\u53D7\\u4F24\\uFF0C\\u961F\\u533B\\u5C06\\u5165\\u573A\\u6CBB\\u7597",UK=H0+3;break;case"treatment":Gq("event").textContent=q.player.name+" \\u5DF2\\u5B8C\\u6210\\u6CBB\\u7597\\uFF0C\\u53EF\\u4EE5\\u7EE7\\u7EED\\u6BD4\\u8D5B",UK=H0+2.5;break;case"goal":')
    s = s.replace('</head>', '<style>.player.injured .stamina{background:#e44b4b}.player.injured .stamina>div{background:#ff8a65}#closeVar:disabled{opacity:.42;cursor:wait}</style>\n</head>', 1) if '.player.injured .stamina' not in s else s
    s = replace_once(s, 'a.lastChild.firstChild.style.transform="scaleX("+l.stamina+")"', 'a.lastChild.firstChild.style.transform="scaleX("+l.stamina+")",a.classList.toggle("injured",!!l.injured)')

    GAME.write_text(s, encoding="utf-8")
    print("Applied v6.2 gameplay feature patch")


if __name__ == "__main__":
    main()
