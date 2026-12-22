"""Simulador web del Metro de Madrid. Ejecutar: python main.py (solo librería estándar)."""
import heapq
import itertools
import json
import math
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from plano_metro import BONUS_4A, BONUS_4B, ESTACIONES, LINEAS

INF = math.inf


def tramos(linea):
    """Pares consecutivos (a, b, minutos) de una línea."""
    _, _, circular, est, mins = LINEAS[linea]
    orden = est + est[:1] if circular else est
    return list(zip(orden, orden[1:], mins))


def nodos_de(estacion, g):
    return [n for n in g if n[0] == estacion]


def construir(punta=False, est_cerradas=(), lin_cerradas=(), tra_cerrados=()):
    """Grafo de estados {(estación, línea): {vecino: minutos}} en lista de adyacencia."""
    g = {(e, l): {} for l, d in LINEAS.items() if l not in lin_cerradas
         for e in d[3] if e not in est_cerradas}
    for l, d in LINEAS.items():
        for a, b, t in tramos(l):
            u, v = (a, l), (b, l)
            if u in g and v in g and f"{a}|{b}|{l}" not in tra_cerrados:
                g[u][v] = g[v][u] = round(t * (d[1] if punta else 1), 2)
    for u in g:
        for v in nodos_de(u[0], g):
            if u != v:
                _, _, transbordo, extra = ESTACIONES[u[0]]
                g[u][v] = transbordo + (extra if punta else 0)
    return g


def dijkstra(g, fuentes):
    """O((V+E) log V), borrado perezoso. Un nodo cerrado no se reabre."""
    dist = {n: fuentes.get(n, INF) for n in g}
    pred, cerrados = {}, set()
    cola = [(d, n) for n, d in fuentes.items()]
    heapq.heapify(cola)
    while cola:
        d, u = heapq.heappop(cola)
        if u in cerrados:
            continue
        cerrados.add(u)
        for v, w in g[u].items():
            if v not in cerrados and d + w < dist[v]:
                dist[v], pred[v] = d + w, u
                heapq.heappush(cola, (d + w, v))
    return dist, pred, []


def bellman_ford(g, fuentes):
    """O(V·E) con parada temprana; devuelve el ciclo negativo si existe."""
    dist = {n: fuentes.get(n, INF) for n in g}
    pred = {}
    for _ in range(len(g)):
        ultimo = None
        for u in g:
            for v, w in g[u].items():
                if dist[u] + w < dist[v] - 1e-9:
                    dist[v], pred[v], ultimo = dist[u] + w, u, v
        if ultimo is None:
            return dist, pred, []
    for _ in range(len(g)):
        ultimo = pred[ultimo]
    ciclo, x = [ultimo], pred[ultimo]
    while x != ultimo:
        ciclo.append(x)
        x = pred[x]
    return dist, pred, [ultimo] + ciclo[::-1]


def floyd_warshall(g):
    """Todos los pares: Θ(V³) en tiempo, Θ(V²) en espacio."""
    nodos = list(g)
    d = {u: {v: 0 if u == v else g[u].get(v, INF) for v in nodos} for u in nodos}
    for k in nodos:
        for i in nodos:
            for j in nodos:
                if d[i][k] + d[k][j] < d[i][j]:
                    d[i][j] = d[i][k] + d[k][j]
    return d


def ruta(g, paradas, algoritmo):
    """Encadena tramos arrastrando el coste por andén, así el transbordo en una parada se cobra."""
    for p in paradas:
        if not nodos_de(p, g):
            raise ValueError(f"{p} está cerrada")
    fuentes = {n: 0 for n in nodos_de(paradas[0], g)}
    historia = []
    for destino in paradas[1:]:
        dist, pred, _ = algoritmo(g, fuentes)
        fuentes = {n: dist[n] for n in nodos_de(destino, g) if dist[n] < INF}
        if not fuentes:
            raise ValueError(f"No hay camino hasta {destino}")
        historia.append(pred)
    fin = min(fuentes, key=fuentes.get)
    camino = [fin]
    for pred in reversed(historia):
        while camino[-1] in pred:
            camino.append(pred[camino[-1]])
    return round(fuentes[fin], 2), camino[::-1]


def pasos(g, camino):
    total, salida = 0, []
    for u, v in zip(camino, camino[1:]):
        total += g[u][v]
        salida.append({"de": u, "a": v, "min": g[u][v], "total": round(total, 2),
                       "tipo": "Transbordo" if u[0] == v[0] else "Tren" if u[1] == v[1] else "Lanzadera"})
    return salida


def api_ruta(q):
    g = construir(q["punta"], q["estaciones"], q["lineas"], q["tramos"])
    origen, destino, medio = q["origen"], q["destino"], q["paradas"]
    ordenes = [medio]
    if q["optimizar"]:
        if len(medio) > 6:
            raise ValueError("Para optimizar el orden, usa como máximo 6 paradas")
        ordenes = itertools.permutations(medio)
    opciones, error = [], None
    for orden in ordenes:
        try:
            paradas = [origen, *orden, destino]
            opciones.append((*ruta(g, paradas, dijkstra), paradas))
        except ValueError as e:
            error = e
    if not opciones:
        raise error
    coste, camino, paradas = min(opciones, key=lambda o: o[0])
    return {"coste": coste, "verificacion": ruta(g, paradas, bellman_ford)[0],
            "paradas": paradas, "pasos": pasos(g, camino)}


def api_encuentro(q):
    g = construir(q["punta"], q["estaciones"], q["lineas"], q["tramos"])
    d = floyd_warshall(g)
    tiempos = {}
    for c in ESTACIONES:
        fila = [min((d[u][v] for u in nodos_de(a, g) for v in nodos_de(c, g)), default=INF)
                for a in q["amigos"]]
        if INF not in fila:
            tiempos[c] = fila
    if not tiempos:
        raise ValueError("No hay ninguna estación alcanzable por todos")
    suma = min(tiempos, key=lambda c: (sum(tiempos[c]), max(tiempos[c])))
    equidad = min(tiempos, key=lambda c: (max(tiempos[c]), sum(tiempos[c])))
    texto = [f"{n}: {c} (suma {round(sum(tiempos[c]), 2)}, máximo {round(max(tiempos[c]), 2)} min)"
             for n, c in (("Menor suma", suma), ("Más justo", equidad))]
    return {"texto": texto}


def api_negativos(q):
    g = construir()
    u, v, w = BONUS_4A if q["caso"] == "4a" else BONUS_4B
    g[u][v] = w
    origen = {("Sol", "L3"): 0}
    if q["caso"] == "4b":
        ciclo = bellman_ford(g, origen)[2]
        suma = sum(g[a][b] for a, b in zip(ciclo, ciclo[1:]))
        return {"texto": ["Ciclo negativo detectado (Bellman-Ford):",
                          " → ".join(" ".join(n) for n in ciclo), f"Suma: {suma} min"],
                "pasos": pasos(g, ciclo)}
    texto, resultado = [f"Lanzadera Ópera L2 → Plaza de España L3 = {w} min"], {}
    for nombre, alg in (("Dijkstra", dijkstra), ("Bellman-Ford", bellman_ford)):
        dist, pred, _ = alg(g, origen)
        camino = [v]
        while camino[-1] in pred:
            camino.append(pred[camino[-1]])
        texto.append(f"{nombre}: {dist[v]} min por " + " → ".join(" ".join(n) for n in camino[::-1]))
        resultado = pasos(g, camino[::-1])
    return {"texto": texto, "pasos": resultado}


PAGINA = r"""<!doctype html><html lang="es"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Metro de Madrid</title>
<style>
*{box-sizing:border-box}body{margin:0;font:14px system-ui;background:#eef1fb;color:#1c2340}
header{background:linear-gradient(90deg,#d6001c,#7b2ff7,#0067d9);color:#fff;padding:12px 20px}h1{margin:0;font-size:22px}
.app{display:flex;flex-wrap:wrap;gap:14px;padding:14px}aside{width:360px;max-width:100%}
main{flex:1;min-width:560px}.card{background:#fff;border-radius:16px;padding:14px;margin-bottom:12px;box-shadow:0 4px 16px #2233661a}
nav{display:flex;gap:6px;margin-bottom:10px}nav button{flex:1;background:#fff}nav .on{background:#7b2ff7;color:#fff}
button,select{font:inherit;border:2px solid #dde1f5;border-radius:10px;padding:8px;cursor:pointer}
select,.ancho{width:100%;margin:4px 0}.principal{background:linear-gradient(90deg,#00a86b,#0090d9);color:#fff;border:0;font-weight:700;font-size:16px}
.fila{display:flex;gap:5px;align-items:center}.fila b{font-size:18px}
.modos button.on{background:#ffcf33;border-color:#e0a800}.chip{color:#fff;border:0;font-weight:700;margin:2px}.chip.off{opacity:.3;text-decoration:line-through}
.total{font-size:34px;font-weight:800;color:#00875a}.tramo{border-left:7px solid;border-radius:6px;background:#f6f7fd;padding:7px 10px;margin:5px 0}
svg{width:100%;max-height:86vh}line,.est{cursor:pointer}.est:hover{stroke:#7b2ff7;stroke-width:6}text{pointer-events:none;font-size:11px}
.ruta{stroke-dasharray:14 7;animation:avanza .8s linear infinite}@keyframes avanza{to{stroke-dashoffset:-21}}
</style>
<header><h1>🚇 Metro de Madrid</h1>Elige tu viaje en el plano o en las listas · red simplificada, minutos simulados</header>
<div class="app"><aside>
<nav><button data-p="viaje">🧭 Viaje</button><button data-p="averias">🚧 Averías</button><button data-p="quedar">🤝 Quedar</button><button data-p="neg">➖ Negativos</button></nav>
<div class="card panel" id="viaje">
<small>Al pulsar una estación del plano:</small><div class="fila modos"><button data-m="origen">🟢 Salida</button><button data-m="destino">🔴 Llegada</button><button data-m="parada">🟡 Parada</button></div>
<p>🟢 Salida<select id="origen"></select><div id="paradas"></div><button class="ancho" onclick="nueva()">➕ Añadir parada intermedia</button>🔴 Llegada<select id="destino"></select>
<p><label><input type="checkbox" id="optimizar"> Ordenar las paradas por mí</label><br><label><input type="checkbox" id="punta" onchange="limpiar()"> ⏰ Hora punta</label></p>
<button class="ancho principal" onclick="calcular()">Calcular ruta</button></div>
<div class="card panel" id="averias">Pulsa una <b>estación</b> o un <b>tramo</b> del plano para cerrarlo o reabrirlo.<p>Líneas:<div id="lineas"></div>
<button class="ancho" onclick="reset()">🔧 Reparar toda la red</button></div>
<div class="card panel" id="quedar">Elige de dónde sale cada persona (pulsa estaciones en el plano).<p id="amigos"></p>
<button class="ancho" onclick="amigos=[];limpiar()">Vaciar</button><button class="ancho principal" onclick="encuentro()">¿Dónde quedamos?</button></div>
<div class="card panel" id="neg">Escenarios académicos con bonificaciones de minutos.
<button class="ancho" onclick="negativos('4a')">🤔 Dijkstra se equivoca</button><button class="ancho" onclick="negativos('4b')">🔁 Ciclo negativo</button></div>
<div class="card" id="res">👆 Elige salida y llegada y pulsa <b>Calcular ruta</b>.</div>
</aside><main class="card"><svg id="mapa" viewBox="0 0 1040 840"></svg></main></div>
<script>
const D=__DATOS__,$=id=>document.getElementById(id),cerr={estaciones:new Set(),lineas:new Set(),tramos:new Set()};
let marcada=[],amigos=[],panel="viaje",modo="origen";
const nombres=Object.keys(D.estaciones).sort((a,b)=>a.localeCompare(b,"es")),opciones=nombres.map(n=>`<option>${n}</option>`).join("");
$("origen").innerHTML=$("destino").innerHTML=opciones;$("origen").value="Moncloa";$("destino").value="Pacífico";
const paradas=()=>[...document.querySelectorAll(".parada")].map(e=>e.value);
function ver(p){panel=p;document.querySelectorAll(".panel").forEach(e=>e.hidden=e.id!=p);document.querySelectorAll("nav button").forEach(b=>b.classList.toggle("on",b.dataset.p==p))}
function elegir(m){modo=m;document.querySelectorAll(".modos button").forEach(b=>b.classList.toggle("on",b.dataset.m==m))}
document.querySelectorAll("nav button").forEach(b=>b.onclick=()=>{ver(b.dataset.p);limpiar()});
document.querySelectorAll(".modos button").forEach(b=>b.onclick=()=>elegir(b.dataset.m));
function limpiar(){marcada=[];dibujar()}
function nueva(valor){const f=document.createElement("div");f.className="fila";
 f.innerHTML=`<b>🟡</b><select class="parada">${opciones}</select><button>✕</button>`;
 if(valor)f.querySelector("select").value=valor;f.querySelector("select").onchange=limpiar;
 f.querySelector("button").onclick=()=>{f.remove();limpiar()};$("paradas").append(f);limpiar()}
$("origen").onchange=$("destino").onchange=limpiar;
function alternar(t,k){cerr[t].has(k)?cerr[t].delete(k):cerr[t].add(k);chips();$("res").textContent="🚧 Red modificada. Vuelve a calcular.";limpiar()}
function chips(){$("lineas").innerHTML=Object.keys(D.lineas).map(l=>`<button class="chip ${cerr.lineas.has(l)?"off":""}" style="background:${D.lineas[l][0]}" onclick="alternar('lineas','${l}')">${l}</button>`).join("")}
function reset(){Object.values(cerr).forEach(s=>s.clear());chips();$("res").textContent="✅ Red restaurada.";limpiar()}
function estacion(n){
 if(panel=="averias")return alternar("estaciones",n);
 if(panel=="quedar"){amigos.push(n);return limpiar()}
 if(panel!="viaje")return;
 if(modo=="parada")return nueva(n);
 $(modo).value=n;if(modo=="origen")elegir("destino");limpiar()}
const pos=n=>[D.estaciones[n][0]*80,(12-D.estaciones[n][1])*70];
function pin(n,color,texto){const [x,y]=pos(n);return `<circle cx="${x}" cy="${y}" r="13" fill="${color}" stroke="#fff" stroke-width="3" class="est" onclick="estacion('${n}')"/><text x="${x}" y="${y+4}" text-anchor="middle" fill="#fff" font-weight="bold">${texto}</text>`}
function dibujar(){
 const punta=$("punta").checked;let s="",t="",usados={};
 for(const l in D.lineas){const [color,factor]=D.lineas[l];
  for(const [a,b,m] of D.tramos[l]){
   const par=[a,b].sort().join(),k=usados[par]||0;usados[par]=k+1;
   const [x1,y1]=pos(a),[x2,y2]=pos(b),o=k*9,id=`${a}|${b}|${l}`;
   const off=cerr.tramos.has(id)||cerr.lineas.has(l)||cerr.estaciones.has(a)||cerr.estaciones.has(b);
   s+=`<line x1="${x1+o}" y1="${y1+o}" x2="${x2+o}" y2="${y2+o}" stroke="${off?"#c5c8d6":color}" stroke-width="8" stroke-linecap="round" ${off?'stroke-dasharray="3 12"':""} ${panel=="averias"?`onclick="alternar('tramos','${id}')"`:""}/>`;
   const x=(x1+x2)/2+o,y=(y1+y2)/2+o+k*9;
   t+=`<rect x="${x-13}" y="${y-9}" width="26" height="15" rx="7" fill="#fff" stroke="${color}" pointer-events="none"/><text x="${x}" y="${y+2}" text-anchor="middle">${+(m*(punta?factor:1)).toFixed(1)}′</text>`}}
 for(const p of marcada){const [x1,y1]=pos(p.de[0]),[x2,y2]=pos(p.a[0]);
  s+=`<line class="ruta" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${p.tipo=="Lanzadera"?"#ff00c8":"#111"}" stroke-width="5" pointer-events="none"/>`}
 for(const n of nombres){const [x,y]=pos(n),[,,tr,extra]=D.estaciones[n];
  s+=`<circle class="est" cx="${x}" cy="${y}" r="8" fill="${cerr.estaciones.has(n)?"#e00":"#fff"}" stroke="#1c2340" stroke-width="3" onclick="estacion('${n}')"><title>${n} · transbordo ${tr+(punta?extra:0)} min</title></circle>`;
  t+=`<text x="${x+12}" y="${y-10}" font-weight="600" stroke="#fff" stroke-width="3" paint-order="stroke">${n}</text>`}
 let pins="";
 if(panel=="viaje"){paradas().forEach((n,i)=>pins+=pin(n,"#e09b00",i+1));pins+=pin($("origen").value,"#00a85a","A")+pin($("destino").value,"#e0002a","B")}
 if(panel=="quedar")amigos.forEach((n,i)=>pins+=pin(n,"#7b2ff7",i+1));
 $("amigos").innerHTML=amigos.map((n,i)=>`<b>${i+1}.</b> ${n}`).join("<br>")||"<i>Todavía no hay nadie.</i>";
 $("mapa").innerHTML=s+t+pins}
async function api(accion,extra={}){
 const q={accion,punta:$("punta").checked,...extra};for(const k in cerr)q[k]=[...cerr[k]];
 $("res").textContent="⏳ Calculando…";
 try{const r=await(await fetch("/api",{method:"POST",body:JSON.stringify(q)})).json();
  if(r.error){$("res").textContent="⚠️ "+r.error;return limpiar()}return r}
 catch(e){$("res").textContent="⚠️ No hay conexión con main.py"}}
function itinerario(pasos){const g=[];
 for(const p of pasos){const u=g[g.length-1];
  if(u&&p.tipo=="Tren"&&u.tipo=="Tren"&&u.linea==p.a[1]){u.a=p.a[0];u.min+=p.min;u.n++}
  else g.push({tipo:p.tipo,linea:p.a[1],de:p.de[0],a:p.a[0],min:p.min,n:1})}
 return g.map(x=>{const c=x.tipo=="Transbordo"?"#999":D.lineas[x.linea][0],min=+x.min.toFixed(2);
  return `<div class="tramo" style="border-color:${c}">`+(x.tipo=="Transbordo"?`🚶 Transbordo en <b>${x.de}</b> a ${x.linea} · ${min} min`:
   `${x.tipo=="Tren"?"🚇":"⚡"} <b style="color:${c}">${x.linea}</b> ${x.de} → <b>${x.a}</b><br><small>${x.n} tramo(s) · ${min} min</small>`)+"</div>"}).join("")}
async function calcular(){
 const r=await api("ruta",{origen:$("origen").value,destino:$("destino").value,paradas:paradas(),optimizar:$("optimizar").checked});if(!r)return;
 marcada=r.pasos;dibujar();
 $("res").innerHTML=`<div class="total">${r.coste} min</div>${r.paradas.join(" → ")}<br><small>✔ Bellman-Ford: ${r.verificacion} min</small>`+itinerario(r.pasos)}
async function encuentro(){if(amigos.length<2){$("res").textContent="Elige al menos dos personas.";return}
 const r=await api("encuentro",{amigos});if(r)$("res").innerHTML=r.texto.map(x=>`<div class="tramo" style="border-color:#7b2ff7">📍 ${x}</div>`).join("")}
async function negativos(caso){$("punta").checked=false;reset();const r=await api("negativos",{caso});
 if(r){marcada=r.pasos;dibujar();$("res").innerHTML=r.texto.map(x=>`<p>${x}</p>`).join("")}}
chips();elegir("origen");ver("viaje");dibujar();
</script></html>"""


class Servidor(BaseHTTPRequestHandler):
    def _enviar(self, cuerpo, tipo):
        self.send_response(200)
        self.send_header("Content-Type", f"{tipo}; charset=utf-8")
        self.end_headers()
        self.wfile.write(cuerpo.encode())

    def do_GET(self):
        datos = {"estaciones": ESTACIONES, "lineas": LINEAS, "tramos": {l: tramos(l) for l in LINEAS}}
        self._enviar(PAGINA.replace("__DATOS__", json.dumps(datos, ensure_ascii=False)), "text/html")

    def do_POST(self):
        try:
            q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            acciones = {"ruta": api_ruta, "encuentro": api_encuentro, "negativos": api_negativos}
            respuesta = acciones[q["accion"]](q)
        except (ValueError, KeyError) as e:
            respuesta = {"error": str(e)}
        self._enviar(json.dumps(respuesta, ensure_ascii=False), "application/json")

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), Servidor)
    url = f"http://127.0.0.1:{servidor.server_port}"
    print(f"Abriendo {url}  (Ctrl+C para salir)")
    webbrowser.open(url)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor cerrado.")