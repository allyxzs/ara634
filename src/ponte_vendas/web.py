"""Interface-objeto: funil de cobre de funilaria, bocas por canal no topo
despejando moedas, etapas em anéis de cobre e gaveta de caixa embaixo."""

PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ARA 634 — Ponte de Vendas</title>
<style>
*{box-sizing:border-box}body{margin:0;font-family:Georgia,'Times New Roman',serif;
background:repeating-linear-gradient(90deg,#e9dcc3 0 118px,#e2d0ae 118px 120px);
color:#4a2c14;min-height:100vh}
header{text-align:center;padding:18px 10px 2px}h1{margin:0;font-size:34px;letter-spacing:1px}
.sub{font-style:italic;color:#7a5a3a;margin:4px 0 0}
.oficina{max-width:760px;margin:10px auto 0;padding:0 12px}
.bocas{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;position:relative;z-index:2}
.boca{background:linear-gradient(#8a5a33,#6e4423);color:#fff4e0;border:3px solid #4a2c14;
border-radius:10px 10px 26px 26px;padding:8px 4px 14px;text-align:center;
box-shadow:0 5px 10px #0003;font-size:14px}
.boca b{display:block;font-size:21px}.boca span{font-size:12px;color:#f0d9b5}
.moedas{position:relative;height:44px}
.moeda{position:absolute;top:-6px;width:20px;height:20px;border-radius:50%;
background:radial-gradient(circle at 35% 35%,#ffe9a8,#d9a441 70%);border:2px solid #9c6b1e;
color:#7a4d0e;font-size:12px;text-align:center;line-height:17px;font-weight:bold;
animation:cai 2.6s ease-in infinite}
@keyframes cai{0%{transform:translateY(0) rotate(0);opacity:0}18%{opacity:1}
100%{transform:translateY(46px) rotate(160deg);opacity:0}}
.funil{margin:0 auto;max-width:680px;filter:drop-shadow(0 12px 14px #0004)}
.anel{margin:0 auto;color:#fff4e0;text-align:center;padding:13px 8px;position:relative;
border-left:4px solid #4a2c14;border-right:4px solid #4a2c14;
clip-path:polygon(0 0,100% 0,calc(100% - 26px) 100%,26px 100%)}
.anel b{font-size:19px}.anel .conv{font-size:13px;color:#ffe1b8}
.anel::before,.anel::after{content:"●";position:absolute;top:14px;color:#3d2410;font-size:11px}
.anel::before{left:34px}.anel::after{right:34px}
.bico{width:74px;height:52px;margin:0 auto;background:linear-gradient(90deg,#7e3f1c,#b4652f,#7e3f1c);
border:4px solid #4a2c14;border-top:0}
.gaveta{max-width:460px;margin:0 auto;background:linear-gradient(#5d3b18,#4a2c14);color:#ffe9a8;
border:4px solid #33200d;border-radius:10px;padding:12px;text-align:center;box-shadow:0 8px 16px #0005}
.gaveta b{font-size:24px}.puxador{width:110px;height:12px;border:3px solid #d9a441;border-top:0;
border-radius:0 0 12px 12px;margin:8px auto 0}
main{max-width:1060px;margin:18px auto 0;padding:0 14px 36px;display:grid;
grid-template-columns:1fr 1fr;gap:16px}
@media(max-width:760px){main{grid-template-columns:1fr}.bocas{grid-template-columns:repeat(2,1fr)}}
.livro{background:#fffaf0;border:3px solid #8a5a33;border-radius:8px;padding:16px;
box-shadow:5px 5px 0 #8a5a3355}
.livro h2{margin-top:0}.linha{display:flex;justify-content:space-between;gap:10px;
border-bottom:1px dashed #c9a86a;padding:7px 0;font-size:15px}
textarea{width:100%;min-height:130px;font-family:ui-monospace,monospace;font-size:12px;
border:2px solid #8a5a33;border-radius:8px;background:#fffdf4;padding:8px}
button{background:#9c5226;color:#fff4e0;border:2px solid #4a2c14;border-radius:8px;
padding:9px 16px;font:inherit;cursor:pointer}button:hover{background:#7e3f1c}
.nota{font-size:13px;color:#7a5a3a;font-style:italic}
</style></head><body>
<header><h1>🪙 Ponte de Vendas</h1>
<p class="sub">ARA 634 · vendas de todos os canais caindo num funil só — funilaria local, 127.0.0.1:6340</p></header>
<section class="oficina" aria-label="Funil de cobre com bocas por canal">
<div class="bocas" id="bocas"></div>
<div class="moedas" aria-hidden="true">
<span class="moeda" style="left:12%">$</span><span class="moeda" style="left:37%;animation-delay:.7s">$</span>
<span class="moeda" style="left:62%;animation-delay:1.3s">$</span><span class="moeda" style="left:86%;animation-delay:1.9s">$</span></div>
<div class="funil" id="funil"></div>
<div class="bico"></div>
<div class="gaveta"><div id="caixa">…</div><div class="puxador"></div></div>
</section>
<main>
<section class="livro"><h2>Livro-caixa da funilaria</h2>
<h3>Ranking de canais (receita)</h3><div id="canais"></div>
<h3>Ranking de produtos</h3><div id="produtos"></div></section>
<section class="livro"><h2>Despejar outro lote</h2>
<p class="nota">Cole registros em JSONL ou CSV (canal, cliente, produto, etapa, valor, data).
Análise 100% local; e-mails e telefones saem mascarados (••••). Buscar de uma URL só pelo
comando <code>importar-url</code> no terminal, com a URL que você indicar.</p>
<textarea id="registros" aria-label="Registros de vendas"></textarea>
<p><button id="analisar">Despejar no funil</button></p>
<div id="resultado"></div></section>
</main>
<script>
const cores=['#c97b4a','#b4652f','#9c5226','#7e3f1c','#5f2d12'];
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function mostrar(d){
 document.getElementById('bocas').innerHTML=d.por_canal.map(c=>
  '<div class="boca">'+esc(c.canal)+'<b>'+c.registros+'</b><span>'+esc(c.receita)+
  ' · conv. '+c.conversao_pct+'%</span></div>').join('');
 const maior=Math.max(...d.funil.map(f=>f.chegaram),1);
 document.getElementById('funil').innerHTML=d.funil.map((f,i)=>
  '<div class="anel" style="background:linear-gradient(90deg,'+cores[i]+','+cores[i]+'cc,'+cores[i]+
  ');width:'+(46+54*f.chegaram/maior)+'%"><b>'+esc(f.etapa)+' · '+f.chegaram+'</b> '+
  '<span class="conv">('+f.conversao_da_anterior_pct+'% da etapa anterior · '+f.na_etapa+' parados aqui)</span></div>').join('');
 document.getElementById('caixa').innerHTML='gaveta: <b>'+esc(d.receita)+'</b><br>'+
  d.vendas_confirmadas+' vendas confirmadas · ticket médio '+esc(d.ticket_medio)+
  ' · conversão '+d.conversao_pct+'%';
 const ordem={};d.ranking_canais.forEach((c,i)=>ordem[c]=i);
 document.getElementById('canais').innerHTML=[...d.por_canal]
  .sort((a,b)=>ordem[a.canal]-ordem[b.canal]).map((c,i)=>
  '<div class="linha"><span>'+(i+1)+'º '+esc(c.canal)+'</span><span>'+esc(c.receita)+
  ' · ticket '+esc(c.ticket_medio)+'</span></div>').join('');
 document.getElementById('produtos').innerHTML=d.ranking_produtos.map((p,i)=>
  '<div class="linha"><span>'+(i+1)+'º '+esc(p.produto)+'</span><span>'+p.unidades+
  ' un. · '+esc(p.receita)+'</span></div>').join('')||'<p>Nenhum produto vendido ainda.</p>';
}
fetch('/api/demo').then(r=>r.json()).then(mostrar);
document.getElementById('analisar').onclick=async()=>{
 const r=await fetch('/api/analisar',{method:'POST',
  headers:{'Content-Type':'application/json'},
  body:JSON.stringify({texto:document.getElementById('registros').value})});
 const d=await r.json();
 document.getElementById('resultado').innerHTML=d.erro?
  '<p>⚠️ '+esc(d.erro)+'</p>':'<p>✅ '+d.total_registros+' registro(s), '+
  d.duplicados_removidos+' duplicado(s) removido(s), receita '+esc(d.receita)+'.</p>';
 if(!d.erro) mostrar(d);
};
</script></body></html>
"""
