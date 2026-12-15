#!/usr/bin/env python3
from pathlib import Path

from build_commentary import GAME


def replace(source, old, new):
    count = source.count(old)
    if count != 1:
        raise RuntimeError(f"Expected one match, found {count}: {old[:120]}")
    return source.replace(old, new, 1)


def main():
    s = GAME.read_text(encoding="utf-8")
    start = s.index("_startReceive(q,A=this.flight)")
    end = s.index("_injure(q,V,A)", start)
    receiving = '''_startReceive(q,A=this.flight){q.receive=null;if(!A||A.shot||this.hands||!q.index||q.actingKeeper)return;let B=this.ball,s=Math.hypot(B.vx,B.vz,B.vy),d=B.vx*q.fx+B.vz*q.fz,w=Math.abs(B.vx*q.fz-B.vz*q.fx),turn=B.y<.7&&d>3&&w>2.1&&s>7&&Math.random()<.35;if(B.y<.32&&!turn)return;let k=B.y>1.48?"head":B.y>.82?"chest":turn?"turn":"cushion";q.receive={kind:k,time:0,duration:{head:.24,chest:.3,turn:.28,cushion:.12}[k],from:{x:B.x,y:B.y,z:B.z},entryFx:q.fx,entryFz:q.fz}},_receive(q,V){let R=q.receive;if(!R)return;R.time+=V;let turn=R.kind==="turn"?.3:0,speed=R.kind==="cushion"?4.2:R.kind==="turn"?3.1:2.2;this._steer(q,R.entryFx-turn*R.entryFz,R.entryFz+turn*R.entryFx,speed,V);if(R.time>=R.duration)q.receive=null},'''
    s = s[:start] + receiving + s[end:]
    s = replace(s, 'if(V.receive){let R=V.receive,t=EU(R.time/R.duration),p=t*t*(3-2*t),F=R.from,l=R.kind==="turn"?.72:.48,h=R.kind==="chest"?1.15:R.kind==="head"?1.58:R.kind==="cushion"?.4:.15;', 'if(V.receive){let R=V.receive,t=EU(R.time/R.duration),p=t*t*(3-2*t),F=R.from,l=R.kind==="turn"?.72:R.kind==="cushion"?.28:.48,h=R.kind==="chest"?Math.max(0,F.y-TV)*.45:R.kind==="head"?Math.max(0,F.y-TV)*.35:0;')
    s = replace(s, 'if(this[D]=!!q.skill,A.hasBall){', 'if(this[D]=!!q.skill,A.receive){(q.pass||q.through||q.shoot)&&(this[B]={...q,time:.45});return}if(A.hasBall){')

    s = replace(s, '_highlight(N){if(!N||this.foulReplay||this.recordTail||this.phase!=="play")return;this._contact(N,null,"Highlight",!1,this.ball.x,this.ball.z)}', '_highlight(N,q="other"){if(!N||this.foulReplay||this.phase!=="play")return;this.highlightTail=null;let V=this._contact(N,null,"Highlight",!1,this.ball.x,this.ball.z);V.outcome=q}')
    s = replace(s, 'this.stats[I].saves++,this._highlight(t),this.onEvent("save"', 'this.stats[I].saves++,a&&this._highlight(t,"parry"),this.onEvent("save"')
    s = replace(s, 'this._highlight(A?.kicker||this.shotCredit),this.onEvent("frameHit"', 'this._highlight(A?.kicker||this.shotCredit,"frame"),this.onEvent("frameHit"')
    s = replace(s, 'this._highlight(this.shotCredit),this._restart(A,"Goal kick"', 'this._highlight(this.shotCredit,"wide"),this._restart(A,"Goal kick"')
    s = replace(s, 'else this.lastTouch.team===A?this._restart(V,"Corner",ZV(q.x)*51.92,ZV(q.z)*33.32):this._highlight(this.shotCredit,"wide"),this._restart(A,"Goal kick",ZV(q.x)*46.2,uq(q.z,-7.4,7.4))', 'else if(this.lastTouch.team===A)this._restart(V,"Corner",ZV(q.x)*51.92,ZV(q.z)*33.32);else{this._highlight(this.shotCredit,"wide"),this._restart(A,"Goal kick",ZV(q.x)*46.2,uq(q.z,-7.4,7.4))}')
    GAME.write_text(s, encoding="utf-8")
    print("Applied v6.2.1 receiving and replay consistency fixes")


if __name__ == "__main__":
    main()
