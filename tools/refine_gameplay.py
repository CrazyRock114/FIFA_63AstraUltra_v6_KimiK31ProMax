#!/usr/bin/env python3
import json
import subprocess
from pathlib import Path

from build_commentary import GAME, OUT, sha256

REAL = {
    "BRA": [("Alisson",1),("Alex Sandro",6),("Gabriel Magalhães",3),("Marquinhos",4),("Danilo Luiz",13),("Casemiro",5),("Bruno Guimarães",8),("Lucas Paquetá",20),("Vinícius Júnior",7),("Matheus Cunha",9),("Raphinha",11)],
    "FRA": [("Mike Maignan",16),("Théo Hernandez",19),("Ibrahima Konaté",15),("Dayot Upamecano",4),("Jules Koundé",5),("Aurélien Tchouaméni",8),("Manu Koné",6),("Rayan Cherki",24),("Kylian Mbappé",10),("Marcus Thuram",9),("Ousmane Dembélé",7)],
    "ARG": [("Emiliano Martínez",23),("Nicolás Tagliafico",3),("Cristian Romero",13),("Lisandro Martínez",6),("Nahuel Molina",26),("Enzo Fernández",24),("Rodrigo De Paul",7),("Alexis Mac Allister",20),("Nico Paz",18),("Julián Álvarez",9),("Lionel Messi",10)],
    "ENG": [("Jordan Pickford",1),("Nico O'Reilly",3),("Marc Guéhi",6),("John Stones",5),("Reece James",24),("Declan Rice",4),("Elliot Anderson",8),("Jude Bellingham",10),("Marcus Rashford",11),("Harry Kane",9),("Bukayo Saka",7)],
    "ESP": [("Unai Simón",23),("Marc Cucurella",24),("Pau Cubarsí",22),("Aymeric Laporte",14),("Pedro Porro",12),("Rodri",16),("Martín Zubimendi",18),("Pedri",20),("Nico Williams",17),("Mikel Oyarzabal",21),("Lamine Yamal",19)],
    "GER": [("Manuel Neuer",1),("David Raum",22),("Nico Schlotterbeck",15),("Jonathan Tah",4),("Joshua Kimmich",6),("Aleksandar Pavlović",5),("Angelo Stiller",16),("Florian Wirtz",17),("Leroy Sané",19),("Nick Woltemade",11),("Jamal Musiala",10)],
    "ITA": [("Gianluigi Donnarumma",1),("Federico Dimarco",3),("Alessandro Bastoni",23),("Alessandro Buongiorno",15),("Giovanni Di Lorenzo",2),("Sandro Tonali",8),("Nicolò Barella",18),("Manuel Locatelli",5),("Federico Chiesa",14),("Mateo Retegui",9),("Mattia Zaccagni",20)],
    "POR": [("Diogo Costa",1),("Nuno Mendes",25),("Rúben Dias",3),("Gonçalo Inácio",14),("João Cancelo",20),("João Neves",15),("Vitinha",23),("Bruno Fernandes",8),("Pedro Neto",18),("Cristiano Ronaldo",7),("Rafael Leão",17)],
    "NED": [("Bart Verbruggen",1),("Jorrel Hato",25),("Virgil van Dijk",4),("Micky van de Ven",15),("Denzel Dumfries",22),("Marten de Roon",3),("Frenkie de Jong",21),("Tijjani Reijnders",14),("Cody Gakpo",11),("Memphis Depay",10),("Donyell Malen",18)],
    "JPN": [("Zion Suzuki",1),("Yūto Nagatomo",5),("Kō Itakura",4),("Tsuyoshi Watanabe",16),("Yukinari Sugawara",2),("Kaishū Sano",24),("Ao Tanaka",7),("Daichi Kamada",15),("Keito Nakamura",13),("Ayase Ueda",18),("Ritsu Dōan",10)],
    "USA": [("Matt Freese",24),("Antonee Robinson",5),("Chris Richards",3),("Tim Ream",13),("Sergiño Dest",2),("Tyler Adams",4),("Weston McKennie",8),("Malik Tillman",17),("Timothy Weah",21),("Folarin Balogun",20),("Christian Pulisic",10)],
    "MEX": [("Raúl Rangel",1),("Jesús Gallardo",23),("César Montes",3),("Johan Vásquez",5),("Jorge Sánchez",2),("Edson Álvarez",4),("Luis Chávez",24),("Gilberto Mora",19),("Alexis Vega",10),("Raúl Jiménez",9),("Roberto Alvarado",25)],
}
ITALY_POOL = [
    ("Gianluigi Donnarumma",1),("Federico Dimarco",3),("Alessandro Bastoni",23),("Alessandro Buongiorno",15),("Giovanni Di Lorenzo",2),("Sandro Tonali",8),("Nicolò Barella",18),("Manuel Locatelli",5),("Federico Chiesa",14),("Mateo Retegui",9),("Mattia Zaccagni",20),
    ("Guglielmo Vicario",12),("Marco Carnesecchi",21),("Andrea Cambiaso",22),("Raoul Bellanova",16),("Riccardo Calafiori",6),("Federico Gatti",4),("Giorgio Scalvini",26),("Nicolò Rovella",17),("Bryan Cristante",10),("Davide Frattesi",7),("Samuele Ricci",11),("Moise Kean",13),("Gianluca Scamacca",19),("Giacomo Raspadori",29),("Lorenzo Lucca",27),
]


def array_end(source, start):
    depth = 0
    quote = None
    escaped = False
    for index in range(start, len(source)):
        char = source[index]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
        elif char in ('"', "'"):
            quote = char
        elif char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth == 0:
                return index + 1
    raise ValueError("Unclosed array")


def main():
    html = GAME.read_text(encoding="utf-8")
    before = sha256(GAME.read_bytes())
    wc_start = html.index("var WC=") + len("var WC=")
    wc_end = array_end(html, wc_start)
    wc_literal = html[wc_start:wc_end]
    node = "let s='';process.stdin.on('data',d=>s+=d);process.stdin.on('end',()=>process.stdout.write(JSON.stringify(eval('('+s+')'))));"
    wc = json.loads(subprocess.run(["node", "-e", node], input=wc_literal, text=True, capture_output=True, check=True).stdout)
    for entry in wc:
        players = REAL[entry[0]]
        entry[3] = "|".join(name for name, _ in players)
        if len(entry) == 4:
            entry.append(" ".join(str(number) for _, number in players))
        else:
            entry[4] = " ".join(str(number) for _, number in players)
    html = html[:wc_start] + json.dumps(wc, ensure_ascii=False, separators=(",", ":")) + html[wc_end:]

    italy = "var ITA_2026=" + json.dumps(ITALY_POOL, ensure_ascii=False, separators=(",", ":")) + ";"
    if "var ITA_2026=" in html:
        start = html.index("var ITA_2026=")
        end = html.index(";var WC=", start) + 1
        html = html[:start] + italy + html[end:]
    else:
        html = html.replace("var WC=", italy + "var WC=", 1)

    start = html.index("pA=WC.map(")
    end = html.index(";function ka", start)
    html = html[:start] + '''pA=WC.map(([N,q,V,A,J],x)=>{let[i,s,o,t,M]=V.split(" ").map(U=>"#"+U),E=A.split("|"),F=J.split(" ").map(Number),R=(ea.s[N]||ITA_2026).filter(C=>!E.includes(C[0]));return{id:N,name:q,cn:gC[x],shirt:i,shorts:s,socks:o,trim:t,ink:M,names:E.concat(R.map(C=>C[0])),numbers:F.concat(R.map(C=>C[1]))}})''' + html[end:]
    html = html.replace("number:Mr[i],appearance:i,role:x", "number:N.numbers?.[i]??Mr[i],appearance:i,role:x", 1)
    html = html.replace("SU=N=>N.archive?{...N,name:Ns[N.role]}:N", "SU=N=>({...N,name:N.name||Ns[N.role]})", 1)

    keeper_start = html.index("_keeper(q,V){")
    keeper_end = html.index("_skill(q,V={", keeper_start)
    keeper = '''_keeper(q,V){let A=yV(q.team),x=this.ball,i=this.flight,F=()=>{let C=x.x-q.x,p=x.z-q.z,m=BV(C,p);m>.01&&(q.fx=C/m,q.fz=p/m)};if(i?.penalty&&i.kicker.team!==q.team){this._steer(q,0,0,0,V),F();return}let s=x.x*A+HV,o=x.z,t=uq(s*.106,1.25,6.3),M=uq(o*t/Math.max(3,s)+o*.06,-3,3),U=5;if(s<11&&Pq(o)<8&&this.lastTeam!==q.team&&(t=uq(s-.8,1,5.6),M=o*.87,U=6.8),i?.shot&&i.kicker.team!==q.team&&x.vx*A<0){let K=q.team?this.ai:tC,l=(q.x-x.x)/x.vx,a=aN(q,"keeping");if(i.time>=MC(K,q,i)&&l>0&&l<1.05){let I=(i.curl||0)*l*l*(.396+.08*a);M=uq(x.z+x.vz*l+I,-4.25,4.25),t=q.x*A+HV,U=4.2+.9*a;let Q=M-q.z;l<.232+.008*a&&Pq(Q)>.42&&q.dive<=0&&!i.diving&&(i.diving=!0,q.dive=1,q.diveDir=ZV(Q),q.vz=q.diveDir*uq(Pq(Q)*5.4,2.7,K.reach*(3.48+.17*a)),q.vx=0,q.fx=A,q.fz=0)}else M=q.z,t=q.x*A+HV}else!this.owner&&s<8.5&&Pq(o)<6&&x.y<2&&(t=uq(s,.1,8.5),M=o,U=6.6);this._steer(q,(-HV+t)*A-q.x,M-q.z,U,V,!0),F()}'''
    html = html[:keeper_start] + keeper + html[keeper_end:]

    cpu_start = html.index("_cpu(q,V){")
    cpu_end = html.index("_separate(){", cpu_start)
    cpu = '''_cpu(q,V){let A=q.team,x=yV(A),i=HV-q.x*x,s=Pq(q.z),o=this.ai,t=hx(this,A),M=uq(o.reading+.17*t+.099*aN(q,"pass"),.28,1.095),U=this.teams[1-A],E=this._goalie(1-A),K=99,l=99,a=0;for(let n of U){if(n.sentOff)continue;let C=(n.x-q.x)*x,p=n.z-q.z,m=BV(C,p);K=Math.min(m,K),(n.index||n.actingKeeper)&&C>0&&Pq(p)<2.8+C*.2&&C<8&&(l=Math.min(l,m),a-=ZV(p)*(8-C)*(.155/(1+Pq(p))))}let B=q.index>0&&i>5&&s<16&&l===99;if(this.think<=0&&q.slide<=0){if(!B&&q.signature&&K<2.48&&i>12&&Math.random()<.29*M&&this._skill(q)){this._moveSkill(q,V);return}let n=this.plans?.[A]?.style,C=!B&&q.index>0&&i>26&&Math.random()<M*(n==="possession"?.22:n==="direct"||n==="counter"?.72:.51);if(B&&i<27||i<10&&s<10||i<21&&s<13&&(K<3||i<16||Math.random()<.34)){let m=ZV(Math.random()-.5);this._kick(q,!0,!1,x,Pq(E.z)>.8?-ZV(E.z):m,.36+Math.random()*.53)}else{let m=B?null:this._passOption(q,C),h=!B&&i<20&&s>11;m&&(!q.index||this.hold>3.6||K<2.59+.42*t||h||m.forward>6&&m.lane>1.59&&m.space>3.2&&Math.random()<M*.48||l<4.6&&m.lane>1.5)&&this._kick(q,!1,C||h,0,0,0,m)}this.think=.19+(1-M)*.42+Math.random()*.18}if(!q.hasBall){this._steer(q,0,0,0,V);return}let I=B?1:i<5&&s>8?.07:1,Q=uq(-q.z/Math.max(i,6)*1.38,-1,1)+uq(a,-1.25,1.25)*M+s0(this.clock*1.6)*.13,r=i<36&&K>2.5;this._steer(q,x*I,Q,q.index?(r?7.86:6.31)*(o.pace+.042*t):1.2,V)}'''
    html = html[:cpu_start] + cpu + html[cpu_end:]
    GAME.write_text(html, encoding="utf-8")

    build_path = OUT / "build.json"
    build = json.loads(build_path.read_text(encoding="utf-8"))
    build.setdefault("preGameplayRefineSha256", before)
    build.update({
        "outputSha256": sha256(GAME.read_bytes()),
        "outputBytes": GAME.stat().st_size,
        "gameplayRefineVersion": 1,
        "realPlayerTeams": len(REAL),
        "realPlayerRosterSize": 26,
        "keeperFacesBall": True,
        "breakawayBackpassAllowed": False,
    })
    build_path.write_text(json.dumps(build, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Applied keeper orientation, breakaway finishing, and real-player names")


if __name__ == "__main__":
    main()
