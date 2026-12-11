"use strict";
const movies=[
{title:"Beyond the Stars",genre:"Sci-Fi",year:"2025",symbol:"✦",a:"#4b347c",b:"#11152e",tag:"FEATURED"},
{title:"The Last Signal",genre:"Thriller",year:"2024",symbol:"◈",a:"#7a3d52",b:"#17101e",tag:"POPULAR"},
{title:"Wild Horizon",genre:"Adventure",year:"2025",symbol:"✧",a:"#376d70",b:"#102a35",tag:"ADVENTURE"},
{title:"A Quiet Promise",genre:"Drama",year:"2023",symbol:"❖",a:"#806047",b:"#2a1828",tag:"DRAMA"},
{title:"Neon Eclipse",genre:"Sci-Fi",year:"2025",symbol:"☾",a:"#5c3d8b",b:"#18132e",tag:"SCI-FI"},
{title:"Hidden Truth",genre:"Thriller",year:"2024",symbol:"◇",a:"#53616d",b:"#171d2a",tag:"MYSTERY"},
{title:"The Faraway Isle",genre:"Adventure",year:"2022",symbol:"⌁",a:"#427b69",b:"#152b2a",tag:"ADVENTURE"},
{title:"After the Rain",genre:"Drama",year:"2024",symbol:"☂",a:"#85516a",b:"#2a1b30",tag:"DRAMA"}];
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
function card(m){return `<article class="movie-card"><div class="poster" style="--a:${m.a};--b:${m.b}" data-symbol="${m.symbol}"><small>${m.tag}</small><b>${esc(m.title)}</b></div><div class="meta"><b>${esc(m.title)}</b><span>${m.genre} · ${m.year}</span></div></article>`}
function render(sel,list){const el=$(sel);if(el)el.innerHTML=list.length?list.map(card).join(""):'<div class="empty">No matching titles found.</div>'}
render("#homeMovies",movies.slice(0,4));render("#allMovies",movies);
function go(v){const el=$("#"+v+"View");if(!el)return;$$(".view").forEach(x=>x.classList.toggle("active",x===el));$$("[data-view]").forEach(x=>x.classList.toggle("active",x.dataset.view===v));if(v==="library")renderLibrary();window.scrollTo(0,0)}
$$("[data-view]").forEach(x=>x.addEventListener("click",()=>go(x.dataset.view)));
$$("[data-goto]").forEach(x=>x.addEventListener("click",()=>go(x.dataset.goto)));
let filter="All";
function filterMovies(){const q=($("#movieSearch")?.value||"").toLowerCase();render("#allMovies",movies.filter(m=>(filter==="All"||m.genre===filter)&&`${m.title} ${m.genre} ${m.year}`.toLowerCase().includes(q)))}
$("#movieSearch")?.addEventListener("input",filterMovies);
$$(".filter").forEach(x=>x.addEventListener("click",()=>{filter=x.dataset.filter;$$(".filter").forEach(b=>b.classList.toggle("active",b===x));filterMovies()}));
let file=null;const input=$("#videoFile"),drop=$("#dropzone");
function setFile(f){if(!f)return;if(!f.type.startsWith("video/"))return toast("Please select a video file.");file=f;$("#fileName").textContent=f.name;$("#fileSize").textContent=(f.size/1048576).toFixed(1)+" MB";$("#fileInfo").hidden=false;drop.hidden=true}
input?.addEventListener("change",e=>setFile(e.target.files?.[0]));
$("#removeFile")?.addEventListener("click",()=>{file=null;input.value="";$("#fileInfo").hidden=true;drop.hidden=false});
drop?.addEventListener("dragover",e=>{e.preventDefault();drop.classList.add("drag")});
drop?.addEventListener("dragleave",()=>drop.classList.remove("drag"));
drop?.addEventListener("drop",e=>{e.preventDefault();drop.classList.remove("drag");setFile(e.dataTransfer.files?.[0])});
const KEY="novaflixProjects";
function projects(){try{const p=JSON.parse(localStorage.getItem(KEY)||"[]");return Array.isArray(p)?p:[]}catch{return []}}
function save(p){try{localStorage.setItem(KEY,JSON.stringify(p));return true}catch{toast("Browser storage is full or unavailable.");return false}}
$("#generateBtn")?.addEventListener("click",()=>{if(!file)return toast("Choose a video first.");if(!$("#rights").checked)return toast("Please confirm you have permission to use this video.");const p={id:Date.now(),name:file.name,size:(file.size/1048576).toFixed(1)+" MB",language:$("#language").value,voice:$("#voice").value,duration:$("#duration").value,subtitles:$("#subtitles").value,date:new Date().toLocaleString(),status:"Project prepared"};if(save([p,...projects()])){toast("Project details saved in this browser.");file=null;input.value="";$("#fileInfo").hidden=true;drop.hidden=false;$("#rights").checked=false;setTimeout(()=>go("library"),450)}});
function renderLibrary(){const p=projects(),el=$("#libraryList");el.innerHTML=p.length?p.map(x=>`<article class="library-item"><div><b>${esc(x.name)}</b><small>${esc(x.status)} · ${esc(x.date)} · ${esc(x.language)} · ${esc(x.size)}</small><small>${esc(x.voice)} · ${esc(x.duration)} · Subtitles: ${esc(x.subtitles)}</small></div><button data-remove="${Number(x.id)}">Remove</button></article>`).join(""):'<div class="empty"><b>Your story library is waiting.</b><p>Prepare your first project in AI Studio.</p><button class="primary" data-goto="generator">Create a recap</button></div>';$$("[data-remove]").forEach(b=>b.addEventListener("click",()=>{save(projects().filter(x=>Number(x.id)!==Number(b.dataset.remove)));renderLibrary()}));el.querySelector("[data-goto]")?.addEventListener("click",()=>go("generator"))}
let timer;function toast(msg){const el=$("#toast");el.textContent=msg;el.classList.add("show");clearTimeout(timer);timer=setTimeout(()=>el.classList.remove("show"),2600)}
