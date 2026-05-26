/* ============================================
   智慧乡村 - 鲁家村 Smart Village
   核心 JS 逻辑 - CesiumJS 3D 地理信息展示
   ============================================ */

const SmartVillage = {};

SmartVillage.state = {
  layers: { boundary: true, farmland: true, teaGarden: true, flowerBase: true, bambooForest: true, residential: true, pois: true },
  dataSources: {},
  poiEntities: [],
  viewer: null,
  currentPoi: null,
  clockInterval: null,
};

const COLORS = {
  boundary: "rgba(56, 189, 248, 0.12)",
  boundaryOutline: "#38bdf8",
  farmland: "rgba(52, 211, 153, 0.25)",
  farmlandOutline: "#34d399",
  teaGarden: "rgba(52, 211, 153, 0.35)",
  teaGardenOutline: "#34d399",
  flowerBase: "rgba(251, 191, 36, 0.25)",
  flowerBaseOutline: "#fbbf24",
  bambooForest: "rgba(74, 222, 128, 0.2)",
  bambooForestOutline: "#4ade80",
  residential: "rgba(248, 113, 113, 0.2)",
  residentialOutline: "#f87171",
};

const POI_CONFIG = {
  service: { color: "#38bdf8", label: "服" },
  tourism: { color: "#34d399", label: "旅" },
  agriculture: { color: "#fbbf24", label: "农" },
  infrastructure: { color: "#a78bfa", label: "基" },
};

function createPoiIcon(category, size = 32) {
  const cfg = POI_CONFIG[category] || POI_CONFIG.service;
  const c = document.createElement("canvas");
  c.width = size; c.height = size;
  const ctx = c.getContext("2d");
  const cx = size / 2, cy = size / 2 - 2, r = size * 0.35;
  ctx.shadowColor = cfg.color; ctx.shadowBlur = 8;
  ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.fillStyle = cfg.color; ctx.fill();
  ctx.shadowBlur = 0;
  ctx.beginPath(); ctx.arc(cx, cy, r * 0.55, 0, Math.PI * 2);
  ctx.fillStyle = "#fff"; ctx.fill();
  ctx.fillStyle = cfg.color;
  ctx.font = "bold " + (size * 0.3) + "px sans-serif";
  ctx.textAlign = "center"; ctx.textBaseline = "middle";
  ctx.fillText(cfg.label, cx, cy + 1);
  return c;
}

SmartVillage.initViewer = function () {
  console.log("[SV] Initializing Cesium Viewer...");
  // Basic safe viewer config - no custom skybox, no terrain promise
  const viewer = new Cesium.Viewer("cesiumContainer", {
    animation: false,
    timeline: false,
    fullscreenButton: false,
    homeButton: false,
    sceneModePicker: false,
    baseLayerPicker: false,
    navigationHelpButton: false,
    infoBox: false,
    selectionIndicator: false,
    geocoder: false,
    skyAtmosphere: new Cesium.SkyAtmosphere(),
    sceneMode: Cesium.SceneMode.SCENE3D,
    backgroundColor: Cesium.Color.fromCssColorString("#0a0e1a"),
  });

  viewer.scene.globe.enableLighting = true;
  viewer.scene.globe.depthTestAgainstTerrain = true;
  viewer.scene.fog.enabled = true;
  viewer.scene.fog.density = 0.0002;
  viewer.scene.backgroundColor = Cesium.Color.fromCssColorString("#0a0e1a");

  // Load terrain asynchronously (non-blocking)
  Cesium.createWorldTerrainAsync({ requestVertexNormals: true })
    .then(tp => { viewer.scene.globe.terrainProvider = tp; console.log("[SV] Terrain loaded"); })
    .catch(e => console.warn("[SV] Terrain error:", e));

  // Set initial camera view
  viewer.camera.setView({
    destination: Cesium.Cartesian3.fromDegrees(119.68, 30.63, 4000),
    orientation: { heading: Cesium.Math.toRadians(0), pitch: Cesium.Math.toRadians(-35), roll: 0 },
  });

  SmartVillage.state.viewer = viewer;
  console.log("[SV] Viewer initialized");
};

SmartVillage.loadVillageInfo = async function () {
  console.log("[SV] Loading village info...");
  const r1 = await fetch("data/village.json");
  const village = await r1.json();
  const r2 = await fetch("data/statistics.json");
  const stats = await r2.json();

  document.getElementById("villageName").textContent = village.name;
  document.getElementById("villageSubtitle").textContent = village.location.province + " · " + village.location.county;
  document.getElementById("infoPopulation").innerHTML = village.overview.population.toLocaleString() + '<span class="unit">人</span>';
  document.getElementById("infoArea").innerHTML = village.overview.area + '<span class="unit">km²</span>';
  document.getElementById("infoIncome").innerHTML = (stats.economy.perCapitaIncome / 10000).toFixed(1) + '<span class="unit">万元</span>';
  document.getElementById("infoTourists").innerHTML = stats.tourism.annualVisitors + '<span class="unit">万人次</span>';

  const a = stats.agriculture;
  document.getElementById("statTea").innerHTML = (a.teaGarden / 1000).toFixed(1) + '<span class="unit">千亩</span>';
  document.getElementById("statFlower").innerHTML = a.flowerBase + '<span class="unit">亩</span>';
  document.getElementById("statBamboo").innerHTML = (a.bambooForest / 1000).toFixed(1) + '<span class="unit">千亩</span>';

  const i = stats.infrastructure;
  document.getElementById("statRoads").innerHTML = i.roads + '<span class="unit">公里</span>';
  document.getElementById("statSolar").innerHTML = i.solarPower + '<span class="unit">kW</span>';
  document.getElementById("statGreen").innerHTML = i.greenCoverage + '<span class="unit">%</span>';

  SmartVillage.renderMiniChart("incomeChart", stats.economy.incomeTrend, "#38bdf8");
  SmartVillage.renderMiniChart("visitorChart", stats.tourism.visitorTrend, "#34d399");
  console.log("[SV] Village info loaded");
};

SmartVillage.renderMiniChart = function (containerId, data, color) {
  const container = document.getElementById(containerId);
  if (!container) return;
  const values = data.map(function (d) { return d.value; });
  const max = Math.max.apply(null, values);
  const min = Math.min.apply(null, values);
  const range = max - min || 1;
  container.innerHTML = "";
  for (let i = 0; i < data.length; i++) {
    const bar = document.createElement("div");
    bar.className = "bar";
    bar.style.height = ((data[i].value - min) / range * 32 + 8) + "px";
    bar.style.background = "linear-gradient(to top, " + color + ", " + color + "88)";
    bar.title = data[i].year + ": " + data[i].value;
    container.appendChild(bar);
  }
};

SmartVillage.loadBoundaryData = async function () {
  console.log("[SV] Loading boundary data...");
  const ds = await Cesium.GeoJsonDataSource.load("data/boundary.geojson", {
    stroke: Cesium.Color.fromCssColorString(COLORS.boundaryOutline),
    strokeWidth: 3,
    fill: Cesium.Color.fromCssColorString(COLORS.boundary),
    markerSize: 0,
    clampToGround: true,
  });

  const colorMap = {
    village_boundary: { fill: "rgba(56, 189, 248, 0.08)", stroke: "#38bdf8", width: 3 },
    farmland: { fill: "rgba(52, 211, 153, 0.25)", stroke: "#34d399", width: 1.5 },
    tea_garden: { fill: "rgba(52, 211, 153, 0.35)", stroke: "#34d399", width: 1.5 },
    flower_base: { fill: "rgba(251, 191, 36, 0.25)", stroke: "#fbbf24", width: 1.5 },
    bamboo_forest: { fill: "rgba(74, 222, 128, 0.2)", stroke: "#4ade80", width: 1.5 },
    residential: { fill: "rgba(248, 113, 113, 0.2)", stroke: "#f87171", width: 1.5 },
  };

  const entities = ds.entities.values;
  for (let i = 0; i < entities.length; i++) {
    const e = entities[i];
    const props = e.properties || {};
    const ft = (props.type && props.type.getValue()) || "";
    const fn = (props.name && props.name.getValue()) || "";
    e.featureType = ft;
    const style = colorMap[ft];
    if (style) {
      e.polygon.material = Cesium.Color.fromCssColorString(style.fill);
      e.polygon.outlineColor = Cesium.Color.fromCssColorString(style.stroke);
      e.polygon.outlineWidth = style.width;
    }
    if (fn && ft !== "village_boundary") {
      e.label = {
        text: fn,
        font: "12px Microsoft YaHei, sans-serif",
        fillColor: Cesium.Color.fromCssColorString("#94a3b8"),
        outlineColor: Cesium.Color.fromCssColorString("#0a0e1a"),
        outlineWidth: 2,
        style: Cesium.LabelStyle.FILL_AND_OUTLINE,
        pixelOffset: new Cesium.Cartesian2(0, -20),
        showBackground: true,
        backgroundColor: Cesium.Color.fromCssColorString("rgba(10, 14, 26, 0.6)"),
        backgroundPadding: new Cesium.Cartesian2(6, 3),
        distanceDisplayCondition: new Cesium.DistanceDisplayCondition(0, 8000),
      };
    }
  }

  SmartVillage.state.viewer.dataSources.add(ds);
  SmartVillage.state.dataSources.boundary = ds;
  console.log("[SV] Boundary loaded, entities:", entities.length);
};

SmartVillage.loadPoiData = async function () {
  console.log("[SV] Loading POI data...");
  const r = await fetch("data/pois.json");
  const pois = await r.json();
  const viewer = SmartVillage.state.viewer;
  const entities = [];

  for (let i = 0; i < pois.length; i++) {
    const poi = pois[i];
    const iconCanvas = createPoiIcon(poi.category);
    const entity = viewer.entities.add({
      id: poi.id,
      name: poi.name,
      position: Cesium.Cartesian3.fromDegrees(poi.coordinates[0], poi.coordinates[1], (poi.coordinates[2] || 50)),
      billboard: {
        image: iconCanvas,
        verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
        scale: 1.0,
        scaleByDistance: new Cesium.NearFarScalar(500, 1.5, 5000, 0.6),
        distanceDisplayCondition: new Cesium.DistanceDisplayCondition(0, 20000),
      },
      label: {
        text: poi.name,
        font: "13px Microsoft YaHei, sans-serif",
        fillColor: Cesium.Color.fromCssColorString("#e2e8f0"),
        outlineColor: Cesium.Color.fromCssColorString("#0a0e1a"),
        outlineWidth: 2,
        style: Cesium.LabelStyle.FILL_AND_OUTLINE,
        pixelOffset: new Cesium.Cartesian2(0, -40),
        showBackground: true,
        backgroundColor: Cesium.Color.fromCssColorString("rgba(10, 14, 26, 0.7)"),
        backgroundPadding: new Cesium.Cartesian2(8, 4),
        distanceDisplayCondition: new Cesium.DistanceDisplayCondition(500, 12000),
      },
      poiData: poi,
    });
    entities.push(entity);
  }

  SmartVillage.state.poiEntities = entities;
  SmartVillage.setupPoiClickHandler();
  console.log("[SV] POIs loaded:", entities.length);
};

SmartVillage.setupPoiClickHandler = function () {
  const viewer = SmartVillage.state.viewer;
  const canvas = viewer.canvas;
  const handler = new Cesium.ScreenSpaceEventHandler(canvas);

  handler.setInputAction(function (click) {
    const picked = viewer.scene.pick(click.position);
    if (Cesium.defined(picked) && Cesium.defined(picked.id)) {
      const data = picked.id.poiData;
      if (data) {
        SmartVillage.showPoiPopup(data, click.position);
        return;
      }
    }
    SmartVillage.hidePoiPopup();
  }, Cesium.ScreenSpaceEventType.LEFT_CLICK);

  handler.setInputAction(function (movement) {
    const picked = viewer.scene.pick(movement.endPosition);
    if (Cesium.defined(picked) && Cesium.defined(picked.id) && picked.id.poiData) {
      canvas.style.cursor = "pointer";
    } else {
      canvas.style.cursor = "default";
    }
  }, Cesium.ScreenSpaceEventType.MOUSE_MOVE);
};

SmartVillage.showPoiPopup = function (poiData, pos) {
  SmartVillage.hidePoiPopup();
  const cfg = POI_CONFIG[poiData.category] || POI_CONFIG.service;
  const bubble = document.getElementById("poiBubble");
  bubble.innerHTML = '<div class="bubble-title">' + cfg.label + " " + poiData.name + '</div>' +
    '<div class="bubble-category">' + poiData.categoryLabel + '</div>' +
    '<div class="bubble-desc">' + poiData.description + '</div>' +
    '<div class="bubble-status"><span class="status-dot-sm"></span> ' + poiData.status + "</div>";
  bubble.style.left = Math.min(pos.x + 15, window.innerWidth - 320) + "px";
  bubble.style.top = Math.min(pos.y - 10, window.innerHeight - 200) + "px";
  bubble.classList.add("show");
};

SmartVillage.hidePoiPopup = function () {
  var bubble = document.getElementById("poiBubble");
  if (bubble) bubble.classList.remove("show");
};

SmartVillage.toggleLayer = function (layerName, enabled) {
  SmartVillage.state.layers[layerName] = enabled;
  var ds = SmartVillage.state.dataSources.boundary;
  if (!ds) return;
  var map = { boundary: "village_boundary", farmland: "farmland", teaGarden: "tea_garden", flowerBase: "flower_base", bambooForest: "bamboo_forest", residential: "residential" };
  var target = map[layerName];
  var entities = ds.entities.values;
  for (var i = 0; i < entities.length; i++) {
    if (entities[i].featureType === target) entities[i].show = enabled;
  }
  var item = document.querySelector('.layer-item[data-layer="' + layerName + '"]');
  if (item) item.classList.toggle("active", enabled);
};

SmartVillage.togglePois = function (enabled) {
  SmartVillage.state.layers.pois = enabled;
  for (var i = 0; i < SmartVillage.state.poiEntities.length; i++) {
    SmartVillage.state.poiEntities[i].show = enabled;
  }
  var item = document.querySelector('.layer-item[data-layer="pois"]');
  if (item) item.classList.toggle("active", enabled);
};

SmartVillage.setupLayerControls = function () {
  var items = document.querySelectorAll(".layer-item");
  for (var i = 0; i < items.length; i++) {
    items[i].addEventListener("click", function () {
      var layer = this.dataset.layer;
      var isActive = this.classList.contains("active");
      if (layer === "pois") SmartVillage.togglePois(!isActive);
      else SmartVillage.toggleLayer(layer, !isActive);
    });
  }
};

SmartVillage.resetView = function () {
  var viewer = SmartVillage.state.viewer;
  viewer.camera.flyTo({
    destination: Cesium.Cartesian3.fromDegrees(119.68, 30.63, 3000),
    orientation: { heading: Cesium.Math.toRadians(0), pitch: Cesium.Math.toRadians(-35), roll: 0 },
    duration: 2,
    easingFunction: Cesium.EasingFunction.QUADRATIC_OUT,
  });
};

SmartVillage.toggleSidebar = function () {
  document.getElementById("sidebar").classList.toggle("collapsed");
};

SmartVillage.toggleFullscreen = function () {
  if (!document.fullscreenElement) document.documentElement.requestFullscreen();
  else document.exitFullscreen();
};

SmartVillage.updateClock = function () {
  var now = new Date();
  var clockEl = document.getElementById("clockDisplay");
  var dateEl = document.getElementById("dateDisplay");
  if (clockEl) clockEl.textContent = now.toLocaleTimeString("zh-CN", { hour12: false });
  if (dateEl) dateEl.textContent = now.toLocaleDateString("zh-CN", { year: "numeric", month: "2-digit", day: "2-digit" });
};

SmartVillage.setupStatusBar = function () {
  SmartVillage.updateClock();
  SmartVillage.state.clockInterval = setInterval(function () {
    SmartVillage.updateClock();
    var viewer = SmartVillage.state.viewer;
    if (viewer) {
      var h = Math.round(viewer.camera.positionCartographic.height);
      var el = document.getElementById("heightDisplay");
      if (el) el.textContent = h.toLocaleString() + " m";
    }
  }, 1000);
};

SmartVillage.setupPoiLegend = function () {
  var legend = document.getElementById("poiLegend");
  if (!legend) return;
  legend.innerHTML =
    '<div class="poi-legend-item"><span class="poi-dot" style="background:#38bdf8"></span> 公共服务</div>' +
    '<div class="poi-legend-item"><span class="poi-dot" style="background:#34d399"></span> 旅游景点</div>' +
    '<div class="poi-legend-item"><span class="poi-dot" style="background:#fbbf24"></span> 农业基地</div>' +
    '<div class="poi-legend-item"><span class="poi-dot" style="background:#a78bfa"></span> 基础设施</div>';
};

SmartVillage.init = function () {
  console.log("[SV] Starting initialization...");

  // Timeout to hide loading screen no matter what
  var safetyTimer = setTimeout(function () {
    var ls = document.getElementById("loadingScreen");
    if (ls) ls.classList.add("hidden");
    console.log("[SV] Safety timer fired");
  }, 8000);

  try {
    SmartVillage.initViewer();
    SmartVillage.setupPoiLegend();
    SmartVillage.setupStatusBar();

    // Async data loading
    (async function () {
      try {
        await SmartVillage.loadVillageInfo();
        await SmartVillage.loadBoundaryData();
        await SmartVillage.loadPoiData();
        SmartVillage.setupLayerControls();

        // Hide loading screen
        clearTimeout(safetyTimer);
        setTimeout(function () {
          document.getElementById("loadingScreen").classList.add("hidden");
          console.log("[SV] Loading complete!");
        }, 500);

        // Fly to village
        setTimeout(function () { SmartVillage.resetView(); }, 1000);
      } catch (e) {
        console.error("[SV] Async init error:", e);
        clearTimeout(safetyTimer);
        document.getElementById("loadingScreen").classList.add("hidden");
      }
    })();
  } catch (e) {
    console.error("[SV] Sync init error:", e);
    clearTimeout(safetyTimer);
    document.getElementById("loadingScreen").classList.add("hidden");
  }
};

// Start when DOM is ready
document.addEventListener("DOMContentLoaded", function () { SmartVillage.init(); });
window.SmartVillage = SmartVillage;