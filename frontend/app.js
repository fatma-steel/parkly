const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];
const tokenKey = "parkly_access_token";
const testAdminKey = "parkly_test_admin";
const testUserKey = "parkly_test_user";
let token = localStorage.getItem(tokenKey);

const demo = {
  lots: [
    {id:"lot-1",name:"Merkez Otopark",address:"Ana terminal",capacity:120},
    {id:"lot-2",name:"AVM Otopark",address:"Batı giriş",capacity:80}
  ],
  spots: [
    {id:"spot-1",lot_id:"lot-1",code:"A-101",floor:0,type:"STANDARD",status:"AVAILABLE"},
    {id:"spot-2",lot_id:"lot-1",code:"A-102",floor:0,type:"STANDARD",status:"OCCUPIED"},
    {id:"spot-3",lot_id:"lot-1",code:"B-201",floor:-1,type:"EV",status:"AVAILABLE"},
    {id:"spot-4",lot_id:"lot-2",code:"C-014",floor:0,type:"DISABLED",status:"OUT_OF_SERVICE"}
  ],
  stations: [
    {id:"station-1",name:"Merkez hızlı şarj",address:"Otopark Girişi",lot_id:"lot-1",usage:72,status:"AVAILABLE"},
    {id:"station-2",name:"AVM AC istasyon",address:"Batı girişi",lot_id:"lot-2",usage:38,status:"CHARGING"},
    {id:"station-3",name:"Havaalanı DC",address:"Dış hatlar",lot_id:null,usage:91,status:"AVAILABLE"}
  ],
  reservations: [
    {id:"res-1",resource:"A-102",kind:"Otopark",start:"Bugün 09:30",status:"CONFIRMED"},
    {id:"res-2",resource:"DC-04",kind:"Şarj",start:"Bugün 14:00",status:"PENDING"}
  ]
};

function todayLabel() {
  $("#today").textContent = new Intl.DateTimeFormat("tr-TR", {weekday:"long",day:"numeric",month:"long",year:"numeric"}).format(new Date());
}

function showToast(message) {
  const toast = $("#toast");
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => toast.classList.remove("show"), 2600);
}

async function api(path, options = {}) {
  const headers = {"Content-Type":"application/json", ...(options.headers || {})};
  if (token) headers.Authorization = `Bearer ${token}`;
  const response = await fetch(path, {...options, headers});
  let data = null;
  try { data = await response.json(); } catch (_) {}
  if (response.status === 401 && token) setLoggedOut();
  if (!response.ok) throw new Error(data?.detail || data?.message || `HTTP ${response.status}`);
  return data;
}
function applyRoleFromToken() {
  try {
  const payload = JSON.parse(atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")));
  const isAdmin = (payload.roles || []).includes("ADMIN");
  $("#profile-name").textContent = isAdmin ? "Admin" : "Kullanıcı";
  $("#profile-role").textContent = isAdmin ? "Yönetici" : "Kullanıcı";
  } catch (_) {}
  }

function setWorkspace() {
applyRoleFromToken();
  $("#workspace").hidden = false;
  $(".topbar").hidden = false;
  syncProfileMenu();
  updateAdminNavigation();
  renderSavedPlan();
  loadDashboard();
}

function syncProfileMenu() {
  const name=$("#profile-name")?.textContent || "Misafir";
  const role=$("#profile-role")?.textContent || "Oturum yok";
  if ($("#profile-menu-name")) $("#profile-menu-name").textContent=name;
  if ($("#profile-menu-role")) $("#profile-menu-role").textContent=role;
  syncSidebarProfile();
}

function syncSidebarProfile() {
  const name=$("#profile-name")?.textContent || "Misafir";
  const role=$("#profile-role")?.textContent || "Oturum yok";
  const loggedIn=$("#workspace") && !$("#workspace").hidden;
  if ($("#sidebar-profile-name")) $("#sidebar-profile-name").textContent=name;
  if ($("#sidebar-profile-role")) $("#sidebar-profile-role").textContent=loggedIn?role:"Giriş yap";
  if ($("#sidebar-profile-avatar")) $("#sidebar-profile-avatar").textContent=(name||"M").charAt(0).toUpperCase();
  if ($("#sidebar-profile-logged-out")) $("#sidebar-profile-logged-out").hidden=loggedIn;
  if ($("#sidebar-profile-logged-in")) $("#sidebar-profile-logged-in").hidden=!loggedIn;
  if ($("#sidebar-menu-account-name")) $("#sidebar-menu-account-name").textContent=name;
  if ($("#sidebar-menu-account-role")) $("#sidebar-menu-account-role").textContent=role;
}

function updateAdminNavigation() {
  const isAdmin = localStorage.getItem(testAdminKey) === "1" || $("#profile-role").textContent === "Yönetici";
  $("#parking-create-nav").hidden = !isAdmin;
  $("#parking-create-nav").setAttribute("aria-hidden", String(!isAdmin));
  if (!isAdmin) $("#parking-create-nav").classList.remove("active");
  if (!isAdmin) {
    $("#reservation-admin-panel")?.setAttribute("hidden","");
    $("#reservation-create-panel")?.removeAttribute("hidden");
  }
}

function setLoggedOut() {
  token = null;
  localStorage.removeItem(tokenKey);
  localStorage.removeItem(testAdminKey);
  localStorage.removeItem(testUserKey);
  window.location.replace("/login.html");
}

function enterTestAdmin() {
  localStorage.setItem(testAdminKey, "1");
  $("#profile-name").textContent = "Admin";
  $("#profile-role").textContent = "Test yöneticisi";
  $("#avatar").textContent = "A";
  setWorkspace();
  updateAdminNavigation();
  showToast("Admin test oturumu açıldı");

  api("/api/v1/auth/login", {
    method:"POST",
    headers:{},
    body:JSON.stringify({email:"admin@example.com", password:"Admin123!"})
  }).then((data) => {
    token = data.access_token;
    localStorage.setItem(tokenKey, token);
    $("#profile-role").textContent = "Yönetici";
    updateAdminNavigation();
    loadDashboard();
  }).catch(() => {});
}

function enterTestUser() {
  localStorage.removeItem(testAdminKey);
  localStorage.setItem(testUserKey, "1");
  $("#profile-name").textContent = "Kullanıcı";
  $("#profile-role").textContent = "Test kullanıcısı";
  $("#avatar").textContent = "K";
  setWorkspace();
  updateAdminNavigation();
  $("#parking-create-nav").hidden=true;
  $("#reservation-admin-panel")?.setAttribute("hidden","");
  $("#reservation-create-panel")?.removeAttribute("hidden");
  showToast("Kullanıcı test oturumu açıldı");
}

$("#logout").addEventListener("click", setLoggedOut);
$("#profile-menu-trigger") && $("#profile-menu-trigger").addEventListener("click",(event)=>{
  event.stopPropagation();
  const menu=$("#profile-menu");
  if (menu) {
    menu.hidden=!menu.hidden;
    $("#profile-menu-trigger").setAttribute("aria-expanded",String(!menu.hidden));
    syncProfileMenu();
  }
});
$("#profile-menu-logout") && $("#profile-menu-logout").addEventListener("click",()=>{
  if ($("#profile-menu")) $("#profile-menu").hidden=true;
  setLoggedOut();
});
$("#sidebar-profile-trigger") && $("#sidebar-profile-trigger").addEventListener("click",(event)=>{
  event.stopPropagation();
  const menu=$("#sidebar-profile-menu");
  menu.hidden=!menu.hidden;
  $("#sidebar-profile-trigger").setAttribute("aria-expanded",String(!menu.hidden));
  syncSidebarProfile();
});
$("#sidebar-profile-logout") && $("#sidebar-profile-logout").addEventListener("click",()=>{
  $("#sidebar-profile-menu").hidden=true;
  setLoggedOut();
});
$("#sidebar-go-login")?.addEventListener("click", () => { window.location.href = "/login.html"; });
document.addEventListener("click",(event)=>{
  if (!event.target.closest(".top-actions") && !event.target.closest(".sidebar-profile-trigger") && !event.target.closest(".sidebar-profile-menu")) {
    if ($("#profile-menu")) $("#profile-menu").hidden=true;
    $("#profile-menu-trigger")?.setAttribute("aria-expanded","false");
    if ($("#sidebar-profile-menu")) $("#sidebar-profile-menu").hidden=true;
    $("#sidebar-profile-trigger")?.setAttribute("aria-expanded","false");
  }
});
$("#refresh").addEventListener("click", () => {
  loadDashboard();
  showToast("Veriler yenilendi");
});
$("#menu-toggle").addEventListener("click", () => $(".sidebar").classList.toggle("open"));

$$(".nav-item[data-view]").forEach((button) => button.addEventListener("click", () => {
  $$(".nav-item").forEach((item) => item.classList.remove("active"));
  button.classList.add("active");
  $$(".view").forEach((view) => view.classList.remove("active"));
  $(`#view-${button.dataset.view}`).classList.add("active");
  $("#page-title").textContent = button.textContent.trim();
  $(".sidebar").classList.remove("open");
  if (button.dataset.view === "parking") setTimeout(renderParkingOperations, 0);
  if (button.dataset.view === "reservations") setTimeout(renderReservationsOperations, 0);
}));

async function loadDashboard() {
  let spots = demo.spots;
  let stations = demo.stations;
  let reservations = demo.reservations;
  let offline = false;
  try {
    const parking = await api("/api/v1/parking/spots?page=1&size=100");
    if (parking?.items) spots = parking.items;
  } catch (_) { offline = true; }
  try {
    const charging = await api("/api/v1/charging/stations?page=1&size=100");
    if (charging?.items) stations = charging.items;
  } catch (_) { offline = true; }
  try {
    reservations = await api("/api/v1/parking/reservations/me");
  } catch (_) { offline = true; }
  $("#offline-notice").hidden = !offline;

  const occupied = spots.filter((spot) => spot.status === "OCCUPIED").length;
  const available = spots.filter((spot) => spot.status === "AVAILABLE").length;
  const maintenance = spots.length - occupied - available;
  const percent = spots.length ? Math.round(occupied / spots.length * 100) : 0;
  $("#kpi-spots").textContent = spots.length;
  $("#kpi-spots-detail").textContent = `${available} alan boş`;
  $("#kpi-charging").textContent = stations.filter((station) => station.status === "CHARGING").length || "3";
  $("#kpi-reservations").textContent = reservations.length;
  $("#kpi-revenue").textContent = "₺0";
  $("#occupancy-value").textContent = `${percent}%`;
  $("#occupancy-badge").textContent = `${percent}% dolu`;
  $("#occupancy-ring").style.background = `conic-gradient(var(--green) 0 ${percent}%,#dfe5ef ${percent}%)`;
  $("#free-count").textContent = available;
  $("#occupied-count").textContent = occupied;
  $("#maintenance-count").textContent = maintenance;
  renderParking(spots);
  renderStations(stations);
  renderReservations(reservations);
  renderActivity(spots);
}

function renderParking(spots) {
  const table = $("#parking-table");
  if (!table) return;
  table.innerHTML = spots.map((spot) => {
    const status = spot.status || "AVAILABLE";
    const statusClass = status === "AVAILABLE" ? "available" : status === "OCCUPIED" ? "occupied" : "out";
    return `<tr><td><strong>${escapeHtml(spot.lot_id || "Merkez")}</strong></td><td>${escapeHtml(spot.code || "-")} · Kat ${escapeHtml(spot.floor ?? 0)}</td><td>${escapeHtml(spot.type || "STANDARD")}</td><td><span class="status-pill ${statusClass}">${escapeHtml(status)}</span></td></tr>`;
  }).join("");
}

function renderStations(stations) {
  const grid = $("#station-grid");
  if (!grid) return;
  grid.innerHTML = stations.map((station) => {
    const usage = station.usage ?? (station.status === "CHARGING" ? 65 : 20);
    return `<article class="station"><div class="station-head"><strong>${escapeHtml(station.name)}</strong><span class="status-pill ${station.status === "CHARGING" ? "occupied" : "available"}">${escapeHtml(station.status || "AVAILABLE")}</span></div><p class="muted">${escapeHtml(station.address || "-")}</p><div class="station-meta"><span>Kullanım</span><strong>%${usage}</strong></div><div class="charger-bar"><i style="width:${usage}%"></i></div></article>`;
  }).join("");
}

function renderReservations(reservations) {
  const list = $("#reservation-list");
  if (!list) return;
  const rows = reservations.length ? reservations : demo.reservations;
  list.innerHTML = rows.map((item) => `
    <div class="reservation-item">
      <div><strong>${escapeHtml(item.resource || item.spot_id || item.charger_id || "Rezervasyon")}</strong><small>${escapeHtml(item.kind || "Otopark")}</small></div>
      <div><small>${escapeHtml(item.start || item.start_at || "-")}</small></div>
      <span class="status-pill ${item.status === "CONFIRMED" ? "available" : "occupied"}">${escapeHtml(item.status || "PENDING")}</span>
    </div>`).join("");
}

function renderActivity(spots) {
  const items = spots.slice(0,4);
  $("#active-list").innerHTML = items.map((spot, index) => `
    <div class="activity"><div class="activity-icon">${index % 2 ? "ϟ" : "P"}</div><div><strong>${escapeHtml(spot.code || "Alan")}</strong><small>${escapeHtml(spot.status || "AVAILABLE")}</small></div><time>${index + 2} dk</time></div>`).join("");
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#039;" }[char]));
}

const planKey = "parkly_parking_plan";
const svgNS = "http://www.w3.org/2000/svg";
let editorMode = "polygon";
let draftPoints = [];
let polygonClosed = false;
let plan = loadPlan();
let dragSlot = null;

function loadPlan() {
  try { return JSON.parse(localStorage.getItem(planKey)) || {points:[],slots:[]}; }
  catch (_) { return {points:[],slots:[]}; }
}

function svgElement(name, attributes = {}) {
  const element = document.createElementNS(svgNS, name);
  Object.entries(attributes).forEach(([key, value]) => element.setAttribute(key, value));
  return element;
}

function svgPoint(svg, event) {
  const point = svg.createSVGPoint();
  point.x = event.clientX;
  point.y = event.clientY;
  return point.matrixTransform(svg.getScreenCTM().inverse());
}

function renderEditor() {
  const svg = $("#parking-editor");
  if (!svg) return;
  svg.querySelectorAll(":scope > :not(.map-grid)").forEach((element) => element.remove());
  if (polygonClosed && plan.points.length >= 3) {
    svg.appendChild(svgElement("polygon", {points:plan.points.map((p) => `${p.x},${p.y}`).join(" "),class:"parking-polygon"}));
  } else if (draftPoints.length) {
    svg.appendChild(svgElement("polyline", {points:draftPoints.map((p) => `${p.x},${p.y}`).join(" "),fill:"none",stroke:"#4f7cff","stroke-width":"3","stroke-dasharray":"7 5"}));
  }
  const points = polygonClosed ? plan.points : draftPoints;
  points.forEach((point, index) => {
    svg.appendChild(svgElement("circle", {cx:point.x,cy:point.y,r:index === 0 ? 8 : 6,class:"polygon-point"}));
  });
  plan.slots.forEach((slot) => renderEditorSlot(svg, slot));
}

function renderEditorSlot(svg, slot) {
  const group = svgElement("g", {"data-slot-id":slot.id,class:"slot-group"});
  const rect = svgElement("rect", {x:slot.x,y:slot.y,width:58,height:32,rx:5,class:`parking-slot ${slot.type === "charging" ? "charging-slot" : ""}`});
  const text = svgElement("text", {x:slot.x + 29,y:slot.y + 20});
  text.textContent = slot.type === "charging" ? `ϟ ${slot.label}` : slot.label;
  group.append(rect, text);
  group.addEventListener("pointerdown", (event) => {
    if (editorMode === "polygon") return;
    event.stopPropagation();
    const point = svgPoint(svg, event);
    dragSlot = {id:slot.id,offsetX:point.x - slot.x,offsetY:point.y - slot.y};
  });
  svg.appendChild(group);
}

function setEditorMode(mode) {
  editorMode = mode;
  $$(".editor-actions .secondary").forEach((button) => button.classList.remove("active"));
  const hints = {polygon:"Çokgen çizmek için haritaya tıklayın.",slot:"Normal park kutusu için alanın içine tıklayın.",charging:"Şarjlı park kutusu için alanın içine tıklayın."};
  $("#canvas-hint").textContent = hints[mode];
  if (mode === "polygon") $("#polygon-mode").classList.add("active");
  if (mode === "slot") $("#slot-mode").classList.add("active");
  if (mode === "charging") $("#charging-mode").classList.add("active");
}

$("#parking-editor")?.addEventListener("click", (event) => {
  if (window.modernParkingBuilder) return;
  const svg = $("#parking-editor");
  const point = svgPoint(svg, event);
  if (editorMode === "polygon") {
    if (polygonClosed) return;
    if (draftPoints.length >= 3) {
      const first = draftPoints[0];
      if (Math.hypot(point.x - first.x, point.y - first.y) < 18) {
        polygonClosed = true;
        plan.points = [...draftPoints];
        draftPoints = [];
        setEditorMode("slot");
        renderEditor();
        showToast("Otopark alanı oluşturuldu");
        return;
      }
    }
    draftPoints.push({x:Math.round(point.x),y:Math.round(point.y)});
    renderEditor();
  } else if (polygonClosed) {
    const type = editorMode === "charging" ? "charging" : "normal";
    const slot = {id:`slot-${Date.now()}`,x:Math.round(point.x - 29),y:Math.round(point.y - 16),type,label:String(plan.slots.length + 1).padStart(2,"0")};
    plan.slots.push(slot);
    renderEditor();
  }
});

$("#parking-editor")?.addEventListener("pointermove", (event) => {
  if (window.modernParkingBuilder) return;
  if (!dragSlot) return;
  const svg = $("#parking-editor");
  const point = svgPoint(svg, event);
  const slot = plan.slots.find((item) => item.id === dragSlot.id);
  if (!slot) return;
  slot.x = Math.round(point.x - dragSlot.offsetX);
  slot.y = Math.round(point.y - dragSlot.offsetY);
  const group = svg.querySelector(`[data-slot-id="${slot.id}"]`);
  if (group) {
    group.querySelector("rect").setAttribute("x", slot.x);
    group.querySelector("rect").setAttribute("y", slot.y);
    group.querySelector("text").setAttribute("x", slot.x + 29);
    group.querySelector("text").setAttribute("y", slot.y + 20);
  }
});

$("#parking-editor")?.addEventListener("pointerup", () => {
  if (window.modernParkingBuilder) return;
  if (dragSlot) { dragSlot = null; localStorage.setItem(planKey, JSON.stringify(plan)); renderSavedPlan(); }
});

$("#polygon-mode")?.addEventListener("click", () => {
  if (window.modernParkingBuilder) return;
  draftPoints = [];
  polygonClosed = false;
  plan.points = [];
  setEditorMode("polygon");
  renderEditor();
});
$("#slot-mode")?.addEventListener("click", () => setEditorMode("slot"));
$("#charging-mode")?.addEventListener("click", () => setEditorMode("charging"));
$("#undo-point")?.addEventListener("click", () => { if (window.modernParkingBuilder) return; draftPoints.pop(); renderEditor(); });
$("#clear-plan")?.addEventListener("click", () => {
  try {
    if (JSON.parse(localStorage.getItem(planKey) || "{}").floors) return;
  } catch (_) {}
  plan = {points:[],slots:[]};
  draftPoints = [];
  polygonClosed = false;
  localStorage.removeItem(planKey);
  setEditorMode("polygon");
  renderEditor();
  renderSavedPlan();
});
$("#save-plan")?.addEventListener("click", () => {
  try {
    if (JSON.parse(localStorage.getItem(planKey) || "{}").floors) return;
  } catch (_) {}
  if (!polygonClosed || plan.points.length < 3) { showToast("Önce otopark alanını kapatın"); return; }
  localStorage.setItem(planKey, JSON.stringify(plan));
  fetch("/api/parking-plan", {
    method:"PUT",
    headers:{"Content-Type":"application/json"},
    body:JSON.stringify(plan)
  }).catch(() => {});
  renderSavedPlan();
  showToast("Otopark planı kaydedildi");
});

function renderPlanIn(svg, interactive = false) {
  svg.querySelectorAll("*").forEach((element) => element.remove());
  if (!plan.points?.length) return;
  svg.appendChild(svgElement("polygon", {points:plan.points.map((p) => `${p.x},${p.y}`).join(" "),class:"parking-polygon"}));
  plan.slots?.forEach((slot) => {
    const rect = svgElement("rect", {x:slot.x,y:slot.y,width:58,height:32,rx:5,class:`parking-slot ${slot.type === "charging" ? "charging-slot" : ""}`});
    const text = svgElement("text", {x:slot.x + 29,y:slot.y + 20});
    text.textContent = slot.type === "charging" ? `ϟ ${slot.label}` : slot.label;
    svg.append(rect, text);
  });
}

function renderSavedPlan() {
  plan = loadPlan();
  if (plan.floors) return;
  const publicSvg = $("#public-map");
  if (plan.points?.length) {
    $("#public-map-empty").hidden = true;
    publicSvg.hidden = false;
    renderPlanIn(publicSvg);
  } else {
    $("#public-map-empty").hidden = false;
    publicSvg.hidden = true;
  }
  if (plan.points?.length) {
    polygonClosed = true;
    draftPoints = [];
  }
  renderEditor();
}

async function hydrateSharedPlan() {
  try {
    const response = await fetch("/api/parking-plan");
    if (!response.ok) return;
    const sharedPlan = await response.json();
    if (sharedPlan.points?.length || sharedPlan.floors?.length) {
      localStorage.setItem(planKey, JSON.stringify(sharedPlan));
      renderSavedPlan();
      window.dispatchEvent(new CustomEvent("parking-plan-loaded", {detail: sharedPlan}));
    }
  } catch (_) {}
}

todayLabel();
setEditorMode(plan.points?.length ? "slot" : "polygon");
hydrateSharedPlan();
if (token) setWorkspace();
else if (localStorage.getItem(testAdminKey) === "1") enterTestAdmin();
else if (localStorage.getItem(testUserKey) === "1") enterTestUser();
else setLoggedOut();

const parkingPlanKey = "parkly_parking_plan";
const occupancyKey = "parkly_slot_occupancy";
const reservationKey = "parkly_reservation_requests";
let parkingOperationsFloor = 0;

function currentRoleIsAdmin() {
  return localStorage.getItem(testAdminKey) === "1" || $("#profile-role")?.textContent === "Yönetici";
}

function parkingPlanFloors() {
  let stored = {};
  try { stored = JSON.parse(localStorage.getItem(parkingPlanKey)) || {}; } catch (_) {}
  if (stored.floors?.length) return stored.floors;
  if (stored.points?.length || stored.slots?.length) {
    return [{name:"Kat 1",points:stored.points||[],slots:stored.slots||[],columns:stored.columns||[],walls:stored.walls||[],ramps:stored.ramps||[],strips:stored.strips||[]}];
  }
  return [{name:"Kat 1",points:[],slots:[
    {id:"demo-a1",x:260,y:220,width:58,height:32,type:"normal",label:"A1"},
    {id:"demo-a2",x:350,y:220,width:58,height:32,type:"charging",label:"A2"},
    {id:"demo-a3",x:440,y:220,width:58,height:32,type:"normal",label:"A3"}
  ]}];
}

function occupancyState() {
  try { return JSON.parse(localStorage.getItem(occupancyKey)) || {}; } catch (_) { return {}; }
}

function saveOccupancyState(state) {
  localStorage.setItem(occupancyKey, JSON.stringify(state));
}

function slotStatus(floorIndex, slotId) {
  return occupancyState()[`${floorIndex}:${slotId}`] || "free";
}

function setSlotStatus(floorIndex, slotId, status) {
  const state=occupancyState();
  state[`${floorIndex}:${slotId}`]=status;
  saveOccupancyState(state);
  window.dispatchEvent(new CustomEvent("parking-occupancy-changed"));
}

function reservationRequests() {
  try { return JSON.parse(localStorage.getItem(reservationKey)) || []; } catch (_) { return []; }
}

function saveReservationRequests(requests) {
  localStorage.setItem(reservationKey, JSON.stringify(requests));
}

function renderParkingOperations() {
  const floors=parkingPlanFloors();
  if (!floors.length) return;
  parkingOperationsFloor=Math.min(parkingOperationsFloor,floors.length-1);
  const tabs=$("#parking-floor-tabs");
  tabs.innerHTML="";
  floors.forEach((floor,index)=>{
    const button=document.createElement("button");
    button.textContent=floor.name;
    button.className=index===parkingOperationsFloor?"active":"";
    button.onclick=()=>{parkingOperationsFloor=index;renderParkingOperations();};
    tabs.appendChild(button);
  });
  $("#parking-floor-title").textContent=floors[parkingOperationsFloor].name;
  $("#parking-admin-help").textContent=currentRoleIsAdmin()?"Yönetici: park alanına tıklayarak dolu/boş değiştirin":"Boş alanlar yeşil, dolu alanlar kırmızı gösterilir";
  drawTopDownParking(floors[parkingOperationsFloor],parkingOperationsFloor);
}

function drawTopDownParking(floor,floorIndex) {
  const svg=$("#public-map");
  if (!svg) return;
  svg.hidden=false;
  $("#public-map-empty").hidden=true;
  svg.querySelectorAll("*").forEach((node)=>node.remove());
  const NS="http://www.w3.org/2000/svg";
  if (floor.points?.length>=3) {
    const polygon=document.createElementNS(NS,"polygon");
    polygon.setAttribute("points",floor.points.map((p)=>`${p.x},${p.y}`).join(" "));
    polygon.setAttribute("class","parking-polygon");
    svg.appendChild(polygon);
  }
  (floor.slots||[]).forEach((slot)=>{
    const status=slotStatus(floorIndex,slot.id);
    const group=document.createElementNS(NS,"g");
    group.setAttribute("data-slot-id",slot.id);
    const slotWidth=slot.width||58;
    const slotHeight=slot.height||32;
    const slotCenterX=slot.x+slotWidth/2;
    const slotCenterY=slot.y+slotHeight/2;
    group.setAttribute("transform",`translate(${slotCenterX} ${slotCenterY}) rotate(${Number(slot.rotation||0)}) translate(${-slotCenterX} ${-slotCenterY})`);
    const rect=document.createElementNS(NS,"rect");
    rect.setAttribute("x",slot.x);
    rect.setAttribute("y",slot.y);
    rect.setAttribute("width",slotWidth);
    rect.setAttribute("height",slotHeight);
    rect.setAttribute("rx","5");
    rect.setAttribute("class",`parking-slot ${status==="occupied"?"occupied-slot":"free-slot"} ${currentRoleIsAdmin()?"admin-toggle":""}`);
    const text=document.createElementNS(NS,"text");
    text.setAttribute("x",slotCenterX);
    text.setAttribute("y",(slotCenterY+4));
    text.setAttribute("text-anchor","middle");
    text.setAttribute("class","parking-slot-label");
    text.textContent=slot.label || slot.id;
    group.append(rect,text);
    if (currentRoleIsAdmin()) {
      group.addEventListener("click",()=>{
        setSlotStatus(floorIndex,slot.id,status==="occupied"?"free":"occupied");
        renderParkingOperations();
      });
    }
    svg.appendChild(group);
  });
}

function escapeReservationHtml(value) {
  return String(value??"").replace(/[&<>"']/g,(char)=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#039;"}[char]));
}

function renderReservationsOperations() {
  const isAdmin=currentRoleIsAdmin();
  $("#reservation-admin-panel").hidden=!isAdmin;
  $("#reservation-create-panel").hidden=isAdmin;
  $("#reservation-list-title").textContent=isAdmin?"Rezervasyon talepler":"Rezervasyonlarım";
  if (isAdmin) renderAdminReservations();
  else renderUserReservationControls();
  renderReservationList();
}

function renderUserReservationControls() {
  const floors=parkingPlanFloors();
  const container=$("#reservation-user-controls");
  container.innerHTML=`
    <form class="reservation-form" id="reservation-request-form">
      <label>Kat<select name="floor">${floors.map((floor,index)=>`<option value="${index}">${escapeReservationHtml(floor.name)}</option>`).join("")}</select></label>
      <input type="hidden" name="slot" id="reservation-slot-input" value="">
      <div class="reservation-selected" id="reservation-selected">Haritadan boş bir alan seçin.</div>
      <div class="reservation-map-wrap"><svg id="reservation-map" viewBox="0 0 900 560" aria-label="Rezervasyon haritası"></svg></div>
      <label>Tarih<input type="date" name="date" value="${new Date().toISOString().slice(0,10)}" required></label>
      <label>Başlangıç<input type="time" name="start" value="09:00" required></label>
      <label>Bitiş<input type="time" name="end" value="10:00" required></label>
      <button type="submit">Rezervasyon talebi gönder</button>
    </form>`;
  const floorSelect=container.querySelector('[name="floor"]');
  const slotInput=container.querySelector("#reservation-slot-input");
  const selectedText=container.querySelector("#reservation-selected");
  const map=container.querySelector("#reservation-map");
  let selectedSlot="";
  function drawReservationMap() {
    const floorIndex=Number(floorSelect.value);
    const floor=floors[floorIndex];
    map.querySelectorAll("*").forEach((node)=>node.remove());
    const NS="http://www.w3.org/2000/svg";
    if (floor.points?.length>=3) {
      const polygon=document.createElementNS(NS,"polygon");
      polygon.setAttribute("points",floor.points.map((p)=>`${p.x},${p.y}`).join(" "));
      polygon.setAttribute("fill","#eef2f8");
      polygon.setAttribute("stroke","#8793aa");
      polygon.setAttribute("stroke-width","3");
      map.appendChild(polygon);
    }
    (floor.slots||[]).forEach((slot)=>{
      const status=slotStatus(floorIndex,slot.id);
      const rect=document.createElementNS(NS,"rect");
      rect.setAttribute("x",slot.x);
      rect.setAttribute("y",slot.y);
      rect.setAttribute("width",slot.width||58);
      rect.setAttribute("height",slot.height||32);
      rect.setAttribute("rx","5");
      rect.setAttribute("class",`reservation-map-slot ${status==="occupied"?"occupied":"free"} ${selectedSlot===slot.id?"selected":""}`);
      const text=document.createElementNS(NS,"text");
      text.setAttribute("x",(slot.x+(slot.width||58)/2));
      text.setAttribute("y",(slot.y+(slot.height||32)/2+4));
      text.setAttribute("text-anchor","middle");
      text.setAttribute("pointer-events","none");
      text.textContent=slot.label||slot.id;
      map.append(rect,text);
      rect.addEventListener("click",()=>{
        if (slotStatus(floorIndex,slot.id)==="occupied") {
          showToast("Bu alan dolu");
          return;
        }
        selectedSlot=slot.id;
        slotInput.value=slot.id;
        selectedText.textContent=`Seçilen alan: ${floor.name} · ${slot.label||slot.id}`;
        drawReservationMap();
      });
    });
  }
  floorSelect.addEventListener("change",()=>{selectedSlot="";slotInput.value="";selectedText.textContent="Haritadan boş bir alan seçin.";drawReservationMap();});
  drawReservationMap();
  container.querySelector("#reservation-request-form").addEventListener("submit",(event)=>{
    event.preventDefault();
    const form=new FormData(event.currentTarget);
    const floorIndex=Number(form.get("floor"));
    const slotId=String(form.get("slot"));
    if (!slotId) { showToast("Boş park alanı bulunamadı"); return; }
    const requests=reservationRequests();
    requests.unshift({
      id:`reservation-${Date.now()}`,
      floorIndex,
      slotId,
      date:String(form.get("date")),
      start:String(form.get("start")),
      end:String(form.get("end")),
      status:"PENDING",
      user:"Kullanıcı"
    });
    saveReservationRequests(requests);
    showToast("Rezervasyon talebi gönderildi");
    renderReservationsOperations();
  });
}

function renderAdminReservations() {
  const requests=reservationRequests();
  const container=$("#reservation-admin-list");
  const pending=requests.filter((request)=>request.status==="PENDING");
  if (!pending.length) { container.innerHTML='<p class="muted">Bekleyen rezervasyon talebi yok.</p>'; return; }
  container.innerHTML=pending.map((request)=>`
    <div class="reservation-request-card" data-request-id="${request.id}">
      <h3>${escapeReservationHtml(parkingPlanFloors()[request.floorIndex]?.name||"Kat")} · ${escapeReservationHtml(request.slotId)}</h3>
      <p>Talep: ${escapeReservationHtml(request.date)} ${escapeReservationHtml(request.start)}-${escapeReservationHtml(request.end)}</p>
      <div class="reservation-request-actions">
        <input type="date" value="${escapeReservationHtml(request.date)}" data-revised-date>
        <input type="time" value="${escapeReservationHtml(request.start)}" data-revised-start>
        <input type="time" value="${escapeReservationHtml(request.end)}" data-revised-end>
        <button class="approve" type="button">Onayla</button>
        <button class="reject" type="button">Reddet</button>
      </div>
    </div>`).join("");
  container.querySelectorAll(".reservation-request-card").forEach((card)=>{
    card.querySelector(".approve").addEventListener("click",()=>{
      const id=card.dataset.requestId;
      const requests=reservationRequests();
      const request=requests.find((item)=>item.id===id);
      if (!request) return;
      const date=card.querySelector("[data-revised-date]").value;
      const start=card.querySelector("[data-revised-start]").value;
      const end=card.querySelector("[data-revised-end]").value;
      const revised=date!==request.date||start!==request.start||end!==request.end;
      request.revisedDate=date;
      request.revisedStart=start;
      request.revisedEnd=end;
      request.status=revised?"REVISED":"APPROVED";
      saveReservationRequests(requests);
      setSlotStatus(request.floorIndex,request.slotId,"occupied");
      showToast(revised?"Rezervasyon revize edilip onaylandı":"Rezervasyon onaylandı");
      renderReservationsOperations();
      if (!$("#view-parking").classList.contains("active")) return;
      renderParkingOperations();
    });
    card.querySelector(".reject").addEventListener("click",()=>{
      const requests=reservationRequests();
      const request=requests.find((item)=>item.id===card.dataset.requestId);
      if (request) request.status="REJECTED";
      saveReservationRequests(requests);
      renderReservationsOperations();
    });
  });
}

function renderReservationList() {
  const requests=reservationRequests();
  const isAdmin=currentRoleIsAdmin();
  const visible=isAdmin?requests:requests.filter((request)=>request.user==="Kullanıcı");
  const container=$("#reservation-list");
  if (!visible.length) { container.innerHTML='<p class="muted">Rezervasyon kaydı yok.</p>'; return; }
  container.innerHTML=visible.map((request)=>{
    const status=request.status==="REVISED"?"REVISED":request.status;
    const statusText={PENDING:"Bekliyor",APPROVED:"Onaylandı",REVISED:"Revize edildi",REJECTED:"Reddedildi"}[status];
    const time=request.status==="REVISED"?`${request.revisedDate} ${request.revisedStart}-${request.revisedEnd}`:`${request.date} ${request.start}-${request.end}`;
    return `<div class="reservation-item">
      <div><strong>${escapeReservationHtml(parkingPlanFloors()[request.floorIndex]?.name||"Kat")} · ${escapeReservationHtml(request.slotId)}</strong><small>${escapeReservationHtml(time)}</small></div>
      <span class="status-pill ${status.toLowerCase()}">${escapeReservationHtml(statusText)}</span>
    </div>`;
  }).join("");
}
