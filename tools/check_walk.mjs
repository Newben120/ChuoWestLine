// Can a visitor get everywhere on the platforms? Fills them on a 0.15 m grid around the things of the station sets.
// node tools/check_walk.mjs
import { readFileSync } from 'node:fs';
const J=(p)=>JSON.parse(readFileSync(new URL('../'+p,import.meta.url)));
const { Line } = await import('../src/line/line.js'); const { left } = await import('../src/line/track.js'); const { Structures } = await import('../src/line/structures.js');
const line=new Line(J('data/route.json'),J('data/section.json'),J('data/operation.json'));
const sets=J('public/sets/index.json');
const fake={tracks:line.tracks,top:line.section.platformHeight.value};
const edge=(p,s)=>Structures.prototype.edge.call(fake,p,s);
const off=(s,e)=>{const c=line.main.at(s),[lx,lz]=left(c);return (e[0]-c.x)*lx+(e[2]-c.z)*lz};
const G=0.15,B=0.27;
for(const st of line.section.stations){const set=Object.values(sets).find(q=>q.station===st.name);const bl=set?.blocks??[];
 for(const p of st.platforms){const [a,b]=p.use,n=Math.floor((b-a-1)/G);const ok=[],lo=[];
  for(let i=0;i<=n;i++){const s=a+0.5+i*G;let [o1,o0]=edge(p,s).map(e=>off(s,e));if(o0>o1)[o0,o1]=[o1,o0];
   const L=p.kind==='island'||p.side==='L',R=p.kind==='island'||p.side==='R';
   const from=o0+0.32,to=o1-0.32;const m=Math.floor((to-from)/G);lo.push(from);const near=bl.filter(q=>s>q[0]-B&&s<q[1]+B);
   ok.push(Array.from({length:m+1},(_,j)=>{const o=from+j*G;return near.some(q=>o>q[2]-B&&o<q[3]+B)?1:0}))}
  const mid=Math.floor(n*0.55);let sj=ok[mid].indexOf(0);const Q=[[mid,sj]];ok[mid][sj]=2;
  while(Q.length){const [i,j]=Q.pop();for(const [di,dj] of [[1,0],[-1,0],[0,1],[0,-1]]){const u=i+di;if(u<0||u>n)continue;const o=lo[i]+(j+dj)*G;let v=di?Math.round((o-lo[u])/G):j+dj;if(ok[u][v]===0){ok[u][v]=2;Q.push([u,v])}}}
  let free=0,got=0;const bad=[];ok.forEach((r,i)=>{r.forEach(x=>{if(x!==1)free++;if(x===2)got++});if(r.some(x=>x===0))bad.push(Math.round(a+0.5+i*G))});
  const col=ok.map((r,i)=>r.some(x=>x===2)?null:Math.round(a+i*G)).filter(x=>x!==null);
  // start position
  const s0=a+(b-a)*0.55,[e1,e0]=edge(p,s0).map(e=>off(s0,e)),f=p.kind==='island'?0.42:p.side==='R'?0.35:0.65,oo=e1+(e0-e1)*f;
  const stuck=bl.some(q=>s0>q[0]-B&&s0<q[1]+B&&oo>q[2]-B&&oo<q[3]+B);
  console.log(st.name,p.id,'use',p.use.join('-'),'reached',(100*got/free).toFixed(1)+'%','whole width closed at',col.length?col[0]+'..'+col.at(-1)+' ('+col.length+')':'none','pockets',[...new Set(bad)].slice(0,12).join(','),stuck?'START INSIDE A THING':'')}}
