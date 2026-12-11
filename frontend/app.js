const movies=[
 {title:"Beyond the Stars",genre:"Sci-Fi",year:"2025",symbol:"✧",c1:"#4b347c",c2:"#11152e",tag:"FEATURED"},
 {title:"The Last Signal",genre:"Thriller",year:"2024",symbol:"⌁",c1:"#7a3d52",c2:"#17101e",tag:"POPULAR"},
 {title:"Wild Horizon",genre:"Adventure",year:"2025",symbol:"◈",c1:"#376d70",c2:"#102a35",tag:"ADVENTURE"},
 {title:"A Quiet Promise",genre:"Drama",year:"2023",symbol:"❋",c1:"#806047",c2:"#2a1828",tag:"DRAMA"},
 {title:"Neon Eclipse",genre:"Sci-Fi",year:"2025",symbol:"☾",c1:"#5c3d8b",c2:"#18132e",tag:"SCI-FI"},
 {title:"Hidden Truth",genre:"Thriller",year:"2024",symbol:"◇",c1:"#53616d",c2:"#171d2a",tag:"MYSTERY"},
 {title:"The Faraway Isle",genre:"Adventure",year:"2022",symbol:"△",c1:"#427b69",c2:"#152b2a",tag:"ADVENTURE"},
 {title:"After the Rain",genre:"Drama",year:"2024",symbol:"✿",c1:"#85516a",c2:"#2a1b30",tag:"DRAMA"}
];
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
function card(m){return `<article class="movie-card"><div class="poster" style="--c1:${m.c1};--c2:${m.c2}" data-symbol="${m.symbol}"><span class="poster-tag">${m.tag}</span><span class="poster-title">${m.title}</span></div><div class="movie-meta"><b>${m.title}</b><span>${m.genre} · ${m.year}</span></div></article>`}
function renderMovies(target,list){$(target).innerHTML=list.length?list.map(card).join(""):`<div class="empty-state">No matching titles found.</div>`}
renderMovies("#homeMovies",movies.slice(0,4));renderMovies("#allMovies",movies);
function go(view){$$(".view").forEach(v=>v.classList.remove("active"));$(`#${view}View`).classList.add("active");$$(".nav-item").forEach(b=>b.classList.toggle("active",b.dataset.view===view));$("#crumb").textContent={home:"Home",movies:"Discover movies",generator:"AI Recap Studio",library:"My recaps"}[view];$("#sidebar").classList.remove("open");window.scrollTo({top:0,behavior:"smooth"});if(view==="library")renderLibrary()}
$$("[data-view]").forEach(b=>b.addEventListener("click",()=>go(b.dataset.view)));
$$("[data-goto]").forEach(b=>b.addEventListener("click",()=>go(b.dataset.goto)));
$("#menuBtn").addEventListener("click",()=>$("#sidebar").classList.toggle("open"));
let activeFilter="All";
function filterMovies(){const q=$("#movieSearch").value.toLowerCase();renderMovies("#allMovies",movies.filter(m=>(activeFilter==="All"||m.genre===activeFilter)&&(`${m.title} ${m.genre} ${m.year}`.toLowerCase().includes(q))))}
$("#movieSearch").addEventListener("input",filterMovies);
$$(".filter").forEach(b=>b.addEventListener("click",()=>{activeFilter=b.dataset.filter;$$(".filter").forEach(x=>x.classList.toggle("active",x===b));filterMovies()}));
let selectedFile=null;
$("#videoFile").addEventListener("change",e=>setFile(e.target.files[0]));
function setFile(file){if(!file)return;if(!file.type.startsWith("video/")){toast("Please choose a video file.");return}selectedFile=file;$("#fileName").textContent=file.name;$("#fileSize").textContent=(file.size/1024/1024).toFixed(1)+" MB";$("#fileInfo").hidden=false;$(".dropzone").style.display="none"}
$("#removeFile").addEventListener("click",()=>{selectedFile=null;$("#videoFile").value="";$("#fileInfo").hidden=true;$(".dropzone").style.display="flex"});
const dz=$("#dropzone");dz.addEventListener("dragover",e=>{e.preventDefault();dz.style.background="#211831"});dz.addEventListener("dragleave",()=>dz.style.background="");dz.addEventListener("drop",e=>{e.preventDefault();dz.style.background="";setFile(e.dataTransfer.files[0])});
function getProjects(){try{return JSON.parse(localStorage.getItem("novaflixProjects")||"[]")}catch{return []}}
function saveProjects(p){localStorage.setItem("novaflixProjects",JSON.stringify(p))}
$("#generateBtn").addEventListener("click",()=>{if(!selectedFile){toast("Upload a video first.");return}if(!$("#rights").checked){toast("Please confirm you have rights to use this video.");return}const project={id:Date.now(),name:selectedFile.name,size:(selectedFile.size/1024/1024).toFixed(1)+" MB",language:$("#language").value,voice:$("#voice").value,duration:$("#duration").value,subtitles:$("#subtitles").value,date:new Date().toLocaleString(),status:"Project prepared"};const projects=getProjects();projects.unshift(project);saveProjects(projects);$("#recapCount").textContent=projects.length;toast("Recap project prepared and saved on this device.");setTimeout(()=>go("library"),700)});
function renderLibrary(){const p=getProjects();$("#recapCount").textContent=p.length;$("#libraryList").innerHTML=p.length?p.map(x=>`<div class="library-item"><div class="library-icon">✦</div><div><b>${escapeHtml(x.name)}</b><small>${x.status} · ${x.date} · ${x.language} · ${x.size}</small></div><button data-delete="${x.id}">Remove</button></div>`).join(""):`<div class="empty-state"><div style="font-size:26px;color:#c39aff">✧</div><b>Your story library is waiting.</b><span>Prepare your first recap project in the AI Studio.</span><br><button class="btn primary" data-goto="generator">Create a recap</button></div>`;$$("[data-delete]").forEach(b=>b.addEventListener("click",()=>{saveProjects(getProjects().filter(x=>x.id!==Number(b.dataset.delete)));renderLibrary()}));$$("[data-goto]").forEach(b=>b.addEventListener("click",()=>go(b.dataset.goto)))}
function escapeHtml(s){return s.replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
let toastTimer;function toast(msg){const t=$("#toast");t.textContent=msg;t.classList.add("show");clearTimeout(toastTimer);toastTimer=setTimeout(()=>t.classList.remove("show"),2600)}
$("#recapCount").textContent=getProjects().length;
