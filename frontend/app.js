// NOVAFLIX frontend API integration
// Keep this file in the same frontend folder as index.html and styles.css.
const API_BASE = "https://novaflix-api.onrender.com";

const movies=[
 {title:"Beyond the Stars",genre:"Sci-Fi",year:"2025",symbol:"",c1:"#4b347c",c2:"#11152e",tag:"FEATURED"},
 {title:"The Last Signal",genre:"Thriller",year:"2024",symbol:"",c1:"#7a3d52",c2:"#17101e",tag:"POPULAR"},
 {title:"Wild Horizon",genre:"Adventure",year:"2025",symbol:"",c1:"#376d70",c2:"#102a35",tag:"ADVENTURE"},
 {title:"A Quiet Promise",genre:"Drama",year:"2023",symbol:"",c1:"#806047",c2:"#2a1828",tag:"DRAMA"},
 {title:"Neon Eclipse",genre:"Sci-Fi",year:"2025",symbol:"",c1:"#5c3d8b",c2:"#18132e",tag:"SCI-FI"},
 {title:"Hidden Truth",genre:"Thriller",year:"2024",symbol:"",c1:"#53616d",c2:"#171d2a",tag:"MYSTERY"},
 {title:"The Faraway Isle",genre:"Adventure",year:"2022",symbol:"",c1:"#427b69",c2:"#152b2a",tag:"ADVENTURE"},
 {title:"After the Rain",genre:"Drama",year:"2024",symbol:"",c1:"#85516a",c2:"#2a1b30",tag:"DRAMA"}
];
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
function card(m){return `<article class="movie-card"><div class="poster" style="--c1:${m.c1};--c2:${m.c2}" data-symbol="${m.symbol}"><span class="poster-tag">${m.tag}</span><span class="poster-title">${m.title}</span></div><div class="movie-meta"><b>${m.title}</b><span>${m.genre}  ${m.year}</span></div></article>`}
function renderMovies(target,list){const el=$(target);if(el)el.innerHTML=list.length?list.map(card).join(""):`<div class="empty-state">No matching titles found.</div>`}
renderMovies("#homeMovies",movies.slice(0,4));renderMovies("#allMovies",movies);

function go(view){
  $$(".view").forEach(v=>v.classList.remove("active"));
  const target=$(`#${view}View`); if(target)target.classList.add("active");
  $$(".nav-item").forEach(b=>b.classList.toggle("active",b.dataset.view===view));
  const crumb=$("#crumb"); if(crumb)crumb.textContent={home:"Home",movies:"Discover movies",generator:"AI Recap Studio",library:"My recaps"}[view]||"";
  const sidebar=$("#sidebar"); if(sidebar)sidebar.classList.remove("open");
  window.scrollTo({top:0,behavior:"smooth"});
  if(view==="library")renderLibrary();
}
$$("[data-view]").forEach(b=>b.addEventListener("click",()=>go(b.dataset.view)));
$$("[data-goto]").forEach(b=>b.addEventListener("click",()=>go(b.dataset.goto)));
const menu=$("#menuBtn"); if(menu)menu.addEventListener("click",()=>$("#sidebar")?.classList.toggle("open"));

let activeFilter="All";
function filterMovies(){const q=($("#movieSearch")?.value||"").toLowerCase();renderMovies("#allMovies",movies.filter(m=>(activeFilter==="All"||m.genre===activeFilter)&&(`${m.title} ${m.genre} ${m.year}`.toLowerCase().includes(q))))}
$("#movieSearch")?.addEventListener("input",filterMovies);
$$(".filter").forEach(b=>b.addEventListener("click",()=>{activeFilter=b.dataset.filter;$$(".filter").forEach(x=>x.classList.toggle("active",x===b));filterMovies()}));

let selectedFile=null;
$("#videoFile")?.addEventListener("change",e=>setFile(e.target.files[0]));
function setFile(file){
  if(!file)return;
  if(!file.type.startsWith("video/")){toast("Please choose a video file.");return}
  selectedFile=file;
  $("#fileName").textContent=file.name;
  $("#fileSize").textContent=(file.size/1024/1024).toFixed(1)+" MB";
  $("#fileInfo").hidden=false;
  $(".dropzone").style.display="none";
}
$("#removeFile")?.addEventListener("click",()=>{selectedFile=null;$("#videoFile").value="";$("#fileInfo").hidden=true;$(".dropzone").style.display="flex"});
const dz=$("#dropzone");
if(dz){
 dz.addEventListener("dragover",e=>{e.preventDefault();dz.style.background="#211831"});
 dz.addEventListener("dragleave",()=>dz.style.background="");
 dz.addEventListener("drop",e=>{e.preventDefault();dz.style.background="";setFile(e.dataTransfer.files[0])});
}

function getProjects(){try{return JSON.parse(localStorage.getItem("novaflixProjects")||"[]")}catch{return []}}
function saveProjects(p){localStorage.setItem("novaflixProjects",JSON.stringify(p))}
async function loadProjectsFromApi(){
  try{
    const r=await fetch(`${API_BASE}/api/projects`);
    if(!r.ok)return;
    const data=await r.json();
    const remote=(data.projects||[]).map(p=>({...p, size:p.size_mb+" MB", date:new Date(p.created_at).toLocaleString()}));
    saveProjects(remote);
    renderLibrary();
  }catch(e){console.warn("NOVAFLIX API unavailable:",e)}
}
$("#generateBtn")?.addEventListener("click",async()=>{
  if(!selectedFile){toast("Upload a video first.");return}
  if(!$("#rights").checked){toast("Please confirm you have rights to use this video.");return}
  const btn=$("#generateBtn"); btn.disabled=true; btn.textContent="Uploading";
  const form=new FormData();
  form.append("file",selectedFile);
  form.append("language",$("#language").value);
  form.append("voice",$("#voice").value);
  form.append("duration",$("#duration").value);
  form.append("subtitles",$("#subtitles").value);
  try{
    const response=await fetch(`${API_BASE}/api/upload`,{method:"POST",body:form});
    const result=await response.json();
    if(!response.ok)throw new Error(result.detail||"Upload failed");
    const p=result.project;
    const projects=getProjects();
    projects.unshift({...p,size:p.size_mb+" MB",date:new Date(p.created_at).toLocaleString()});
    saveProjects(projects);
    $("#recapCount").textContent=projects.length;
    toast("Video uploaded. AI processing will be added in the next stage.");
    selectedFile=null; $("#videoFile").value=""; $("#fileInfo").hidden=true; 
    $(".dropzone").style.display="flex";
    setTimeout(()=>go("library"),700);
  }catch(err){toast(err.message||"Could not connect to NOVAFLIX API.");}
  finally{btn.disabled=false;btn.textContent="Generate my recap"}
});
function renderLibrary(){
 const p=getProjects(); const count=$("#recapCount"); if(count)count.textContent=p.length;
 const list=$("#libraryList"); if(!list)return;
 list.innerHTML=p.length?p.map(x=>`<div class="library-item"><div class="library-icon"></div><div><b>${escapeHtml(x.name)}</b><small>${escapeHtml(x.status||"Uploaded")}  ${escapeHtml(x.date||"")}  ${escapeHtml(x.language||"")}  ${escapeHtml(x.size||"")}</small></div><button data-delete="${escapeHtml(String(x.id))}">Remove</button></div>`).join(""):`<div class="empty-state"><b>Your story library is waiting.</b><span>Upload your first video in AI Studio.</span><br><button class="btn primary" data-goto="generator">Create a recap</button></div>`;
 $$("[data-delete]").forEach(b=>b.addEventListener("click",async()=>{
   const id=b.dataset.delete;
   try{await fetch(`${API_BASE}/api/projects/${encodeURIComponent(id)}`,{method:"DELETE"})}catch(e){}
   saveProjects(getProjects().filter(x=>String(x.id)!==String(id)));renderLibrary();
 }));
 $$("[data-goto]").forEach(b=>b.addEventListener("click",()=>go(b.dataset.goto)));
}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
let toastTimer;function toast(msg){const t=$("#toast");if(!t)return;t.textContent=msg;t.classList.add("show");clearTimeout(toastTimer);toastTimer=setTimeout(()=>t.classList.remove("show"),3000)}
if($("#recapCount"))$("#recapCount").textContent=getProjects().length;
loadProjectsFromApi();
