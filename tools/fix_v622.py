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
    s = replace(s, 'F=()=>{let C=x.x-q.x,p=x.z-q.z,m=BV(C,p);m>.01&&(q.fx=C/m,q.fz=p/m)}', 'F=()=>{let C=x.x-q.x,p=x.z-q.z,m=BV(C,p);if(q.dive>0||this.phase==="goal"||C*A<0||m<=.01){q.fx=B,q.fz=D;return}q.fx=C/m,q.fz=p/m}')
    s = replace(s, 'i=this.flight,F=()=>', 'i=this.flight,B=q.fx,D=q.fz,F=()=>')
    s = replace(s, '_highlight(N,q="other"){if(!N||this.foulReplay||this.phase!=="play")return;', '_highlight(N,q="other"){if(!N||this.foulReplay||this.replay||this.phase!=="play")return;')
    s = replace(s, 'if(this.highlightTail&&!this.foulReplay&&this.clock>=this.highlightTail.readyAt&&["ready","restart","stoppage"].includes(this.phase))', 'if(this.phase==="goal"||this.replay||this.stop?.clip){this.highlightTail=null;return}if(this.highlightTail&&!this.foulReplay&&this.clock>=this.highlightTail.readyAt&&["ready","restart","stoppage"].includes(this.phase))')
    s = replace(s, 'showIncident(N,q=!1){if(this.foulReplay||!N||N.frames.length<2)return!1;let V=', 'showIncident(N,q=!1){if(this.foulReplay||!N||N.frames.length<2)return!1;if(N?.reason==="Highlight"&&(this.phase==="goal"||this.replay||N.ends!==this.ends||this.stop?.clip))return this.highlightTail=null,!1;let V=')
    s = replace(s, 'this.score[V]++,this.phase="goal"', 'this.highlightTail=null,this.recordTail?.reason==="Highlight"&&(this.recordTail=null),this.score[V]++,this.phase="goal"')
    s = replace(s, 'this.ends=this.period%2?1:-1,this._timeReset();', 'this.ends=this.period%2?1:-1,this.highlightTail=null,this._timeReset();')
    GAME.write_text(s, encoding="utf-8")
    print("Applied v6.2.2 keeper and goal replay fixes")


if __name__ == "__main__":
    main()
