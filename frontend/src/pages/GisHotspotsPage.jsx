import React, { useState, useEffect, useRef } from 'react';
import { MapContainer, TileLayer, CircleMarker, Circle, Popup, GeoJSON, useMap } from 'react-leaflet';
import {
  MapPin,
  Sliders,
  RefreshCw,
  AlertTriangle,
  Layers,
  Users,
  Compass,
  Maximize2,
  Droplets,
  Construction,
  HeartPulse,
  Zap,
  Sparkles,
  GraduationCap,
  Info,
  CheckCircle2,
  AlertCircle
} from 'lucide-react';
import { getHotspots, getTalukas } from '../services/api';

// Center of Nagpur District rural expanse
const NAGPUR_CENTER = [21.1458, 79.0882];

// 100% Free, Keyless Basemap Layers for Leaflet
const BASE_MAPS = {
  osm: {
    id: 'osm',
    name: 'Street (OSM)',
    url: 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    maxZoom: 19,
  },
  satellite: {
    id: 'satellite',
    name: 'Satellite (Esri)',
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    attribution: 'Tiles &copy; Esri &mdash; Source: Esri, Maxar, Earthstar Geographics',
    maxZoom: 19,
  },
  topo: {
    id: 'topo',
    name: 'Topographic',
    url: 'https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',
    attribution: '&copy; <a href="https://opentopomap.org">OpenTopoMap</a> (&copy; <a href="https://openstreetmap.org">OSM</a>)',
    maxZoom: 17,
  },
};

const SECTOR_CONFIG = {
  Water: { label: 'Water Supply', icon: Droplets, color: '#2563eb', bg: 'bg-blue-50', border: 'border-blue-200', text: 'text-blue-700' },
  Roads: { label: 'Roads & Bridges', icon: Construction, color: '#059669', bg: 'bg-emerald-50', border: 'border-emerald-200', text: 'text-emerald-700' },
  Healthcare: { label: 'Healthcare & PHC', icon: HeartPulse, color: '#e11d48', bg: 'bg-rose-50', border: 'border-rose-200', text: 'text-rose-700' },
  Electricity: { label: 'Power & Feeder', icon: Zap, color: '#d97706', bg: 'bg-amber-50', border: 'border-amber-200', text: 'text-amber-700' },
  Sanitation: { label: 'Sanitation & SBM', icon: Sparkles, color: '#9333ea', bg: 'bg-purple-50', border: 'border-purple-200', text: 'text-purple-700' },
  Education: { label: 'School Infra', icon: GraduationCap, color: '#0891b2', bg: 'bg-cyan-50', border: 'border-cyan-200', text: 'text-cyan-700' },
  'Multi-Sector': { label: 'Multi-Sector', icon: Layers, color: '#4f46e5', bg: 'bg-indigo-50', border: 'border-indigo-200', text: 'text-indigo-700' },
};

function MapFlyTo({ target }) {
  const map = useMap();
  useEffect(() => {
    if (target) {
      map.flyTo([target.latitude, target.longitude], target.zoom || 11, {
        duration: 1.2,
      });
    }
  }, [target, map]);
  return null;
}

export default function GisHotspotsPage({ setSelectedVillage, setActiveTab }) {
  const [baseMap, setBaseMap] = useState('osm');
  const [category, setCategory] = useState('All');
  const [severity, setSeverity] = useState('All');
  const [selectedTaluka, setSelectedTaluka] = useState('All');
  const [targetType, setTargetType] = useState('complaints'); // complaints | villages | all
  const [epsKm, setEpsKm] = useState(8.0);
  const [minSamples, setMinSamples] = useState(3);

  const [talukas, setTalukas] = useState([]);
  const [hotspotData, setHotspotData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedCluster, setSelectedCluster] = useState(null);
  const [mapTarget, setMapTarget] = useState({ latitude: NAGPUR_CENTER[0], longitude: NAGPUR_CENTER[1], zoom: 9 });

  useEffect(() => {
    fetchTalukas();
  }, []);

  useEffect(() => {
    fetchHotspots();
  }, [category, severity, selectedTaluka, targetType, epsKm, minSamples]);

  const fetchTalukas = async () => {
    try {
      const res = await getTalukas();
      setTalukas(res.data || []);
    } catch (err) {
      console.error('Failed to load talukas:', err);
    }
  };

  const fetchHotspots = async () => {
    setLoading(true);
    try {
      const res = await getHotspots({
        category: category === 'All' ? null : category,
        severity: severity === 'All' ? null : severity,
        taluka: selectedTaluka === 'All' ? null : selectedTaluka,
        eps_km: epsKm,
        min_samples: minSamples,
        target_type: targetType,
      });
      setHotspotData(res.data);
      if (res.data?.clusters?.length > 0) {
        setSelectedCluster(res.data.clusters[0]);
      } else {
        setSelectedCluster(null);
      }
    } catch (err) {
      console.error('Failed to fetch GIS hotspots:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleFocusCluster = (cluster) => {
    setSelectedCluster(cluster);
    if (cluster?.centroid) {
      setMapTarget({
        latitude: cluster.centroid.latitude,
        longitude: cluster.centroid.longitude,
        zoom: 11,
      });
    }
  };

  const resetFilters = () => {
    setCategory('All');
    setSeverity('All');
    setSelectedTaluka('All');
    setTargetType('complaints');
    setEpsKm(8.0);
    setMinSamples(3);
    setMapTarget({ latitude: NAGPUR_CENTER[0], longitude: NAGPUR_CENTER[1], zoom: 9 });
  };

  // GeoJSON style for corridor polygons
  const geojsonPolygonStyle = (feature) => {
    const secColor = feature?.properties?.color || '#2563eb';
    return {
      fillColor: secColor,
      fillOpacity: 0.16,
      color: secColor,
      weight: 2,
      dashArray: '4 4',
    };
  };

  const totalArea = hotspotData?.clusters?.reduce((acc, c) => acc + (c.area_sq_km || 0), 0) || 0;

  return (
    <div className="space-y-6">
      {/* Top Banner / Breadcrumb */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-slate-200">
        <div>
          <div className="flex items-center gap-2">
            <span className="p-2 rounded-lg bg-blue-50 border border-blue-200 text-blue-600">
              <Compass className="w-5 h-5" />
            </span>
            <div>
              <h1 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight">
                Nagpur Rural GIS Hotspot Detection & Corridor Analysis
              </h1>
              <p className="text-xs text-slate-500">
                Haversine Spherical DBSCAN Density Clustering • Validated Geographic Bounds (20.45°N–21.85°N, 78.20°E–79.75°E)
              </p>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs px-2.5 py-1 rounded-md bg-white border border-slate-200 text-slate-600 font-mono shadow-sm">
            EPSG:4326 (WGS84) &rarr; EPSG:32644 (UTM 44N)
          </span>
          <button
            onClick={() => setMapTarget({ latitude: NAGPUR_CENTER[0], longitude: NAGPUR_CENTER[1], zoom: 9 })}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white hover:bg-slate-50 border border-slate-200 text-xs text-slate-700 font-medium transition shadow-sm"
          >
            <Maximize2 className="w-3.5 h-3.5 text-slate-500" />
            Recenter District
          </button>
        </div>
      </div>

      {/* Origin Notice Banner */}
      <div className="bg-blue-50/80 border border-blue-200 rounded-xl p-3.5 flex items-start gap-3 text-xs shadow-sm">
        <Info className="w-4 h-4 text-blue-600 shrink-0 mt-0.5" />
        <div className="text-slate-700 leading-relaxed">
          <strong className="text-slate-900">Authentic Spatial Distinction: </strong>
          Points labelled <span className="text-emerald-700 font-semibold font-mono bg-emerald-100/60 px-1 rounded">complaint_location</span> represent field-verified citizen grievance coordinates. Points labelled <span className="text-cyan-700 font-semibold font-mono bg-cyan-100/60 px-1 rounded">village_centroid</span> represent official Census 2011 administrative village centroids for Nagpur rural villages. No coordinates are fabricated.
        </div>
      </div>

      {/* KPI Stats Row */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 sm:gap-4">
        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500">Active Hotspots</span>
            <span className="w-2.5 h-2.5 rounded-full bg-rose-500 animate-pulse"></span>
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-1 tabular-nums">
            {hotspotData?.clusters_count || 0}
          </div>
          <p className="text-[11px] text-slate-500 mt-0.5">DBSCAN Density Clusters</p>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500">Clustered Incidents</span>
            <Users className="w-3.5 h-3.5 text-blue-600" />
          </div>
          <div className="text-2xl font-bold text-blue-600 mt-1 tabular-nums">
            {hotspotData?.clustered_points_count || 0}
          </div>
          <p className="text-[11px] text-slate-500 mt-0.5">
            of {hotspotData?.total_points_evaluated || 0} total points ({hotspotData?.noise_points_count || 0} isolated noise)
          </p>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500">Corridor Surface</span>
            <Layers className="w-3.5 h-3.5 text-emerald-600" />
          </div>
          <div className="text-2xl font-bold text-emerald-600 mt-1 tabular-nums">
            {totalArea.toFixed(1)} <span className="text-xs font-normal text-slate-500">km²</span>
          </div>
          <p className="text-[11px] text-slate-500 mt-0.5">Shapely Buffered Envelopes</p>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500">Geographic Quality</span>
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-1 tabular-nums">
            100%
          </div>
          <p className="text-[11px] text-slate-500 mt-0.5">
            {hotspotData?.invalid_records_excluded || 0} invalid coords rejected
          </p>
        </div>
      </div>

      {/* Control & Filter Suite */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
        {/* Sector Quick Filters */}
        <div>
          <div className="flex items-center justify-between mb-2">
            <label className="text-xs font-semibold text-slate-700 uppercase tracking-wider">
              Filter by Sector Hotspot
            </label>
            {category !== 'All' && (
              <button
                onClick={() => setCategory('All')}
                className="text-[11px] text-blue-600 font-medium hover:underline"
              >
                Reset to All Sectors
              </button>
            )}
          </div>
          <div className="flex flex-wrap gap-2">
            {['All', 'Water', 'Roads', 'Healthcare', 'Electricity', 'Sanitation', 'Education'].map((cat) => {
              const cfg = SECTOR_CONFIG[cat];
              const isActive = category === cat;
              return (
                <button
                  key={cat}
                  onClick={() => setCategory(cat)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition flex items-center gap-1.5 ${
                    isActive
                      ? 'bg-blue-600 text-white shadow-sm'
                      : 'bg-slate-100 text-slate-700 hover:bg-slate-200 border border-slate-200'
                  }`}
                >
                  {cfg?.icon && <cfg.icon className="w-3.5 h-3.5" />}
                  <span>{cat === 'All' ? 'All Sectors' : cfg?.label || cat}</span>
                  {hotspotData?.sector_breakdown?.[cat] !== undefined && (
                    <span className={`ml-1 text-[10px] px-1.5 py-0.2 rounded-full font-mono ${
                      isActive ? 'bg-blue-700 text-white' : 'bg-slate-200 text-slate-700'
                    }`}>
                      {hotspotData.sector_breakdown[cat]}
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        </div>

        {/* Secondary Parameters Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 pt-3 border-t border-slate-100">
          {/* Target Type Selector */}
          <div className="space-y-1.5">
            <label className="text-xs text-slate-600 block font-medium">Data Target:</label>
            <select
              value={targetType}
              onChange={(e) => setTargetType(e.target.value)}
              className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-800 px-3 py-2 focus:outline-none focus:border-blue-500 shadow-sm"
            >
              <option value="complaints">Field Complaints Only</option>
              <option value="villages">Village Centroids Only</option>
              <option value="all">All Combined (Complaints + Centroids)</option>
            </select>
          </div>

          {/* Severity Selector */}
          <div className="space-y-1.5">
            <label className="text-xs text-slate-600 block font-medium">Severity Level:</label>
            <select
              value={severity}
              onChange={(e) => setSeverity(e.target.value)}
              className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-800 px-3 py-2 focus:outline-none focus:border-blue-500 shadow-sm"
            >
              <option value="All">All Severities</option>
              <option value="Critical">Critical Only</option>
              <option value="High">High & Critical</option>
              <option value="Medium">Medium & Above</option>
            </select>
          </div>

          {/* Taluka Selector */}
          <div className="space-y-1.5">
            <label className="text-xs text-slate-600 block font-medium">Taluka Filter:</label>
            <select
              value={selectedTaluka}
              onChange={(e) => setSelectedTaluka(e.target.value)}
              className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-800 px-3 py-2 focus:outline-none focus:border-blue-500 shadow-sm"
            >
              <option value="All">Entire Nagpur Rural (13 Talukas)</option>
              {talukas.map((t) => (
                <option key={t.taluka_name} value={t.taluka_name}>
                  {t.taluka_name}
                </option>
              ))}
            </select>
          </div>

          {/* Epsilon Radius Slider */}
          <div className="space-y-1.5">
            <div className="flex justify-between text-xs">
              <span className="text-slate-600 font-medium">Radius (&epsilon;):</span>
              <span className="font-mono font-bold text-blue-600">{epsKm.toFixed(1)} km</span>
            </div>
            <input
              type="range"
              min="3"
              max="25"
              step="0.5"
              value={epsKm}
              onChange={(e) => setEpsKm(parseFloat(e.target.value))}
              className="w-full accent-blue-600 bg-slate-200 rounded-lg h-1.5 cursor-pointer"
            />
            <p className="text-[10px] text-slate-500">Rural inter-village distance</p>
          </div>

          {/* Min Samples Slider */}
          <div className="space-y-1.5">
            <div className="flex justify-between text-xs">
              <span className="text-slate-600 font-medium">Min. Points (minPts):</span>
              <span className="font-mono font-bold text-blue-600">{minSamples} pts</span>
            </div>
            <input
              type="range"
              min="2"
              max="10"
              step="1"
              value={minSamples}
              onChange={(e) => setMinSamples(parseInt(e.target.value, 10))}
              className="w-full accent-blue-600 bg-slate-200 rounded-lg h-1.5 cursor-pointer"
            />
            <p className="text-[10px] text-slate-500">Core cluster density threshold</p>
          </div>
        </div>
      </div>

      {/* Main Map & Hotspot Drawer Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Leaflet Map Column */}
        <div className="lg:col-span-2 bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm h-[620px] relative">
          {loading && (
            <div className="absolute inset-0 bg-white/70 backdrop-blur-sm z-[500] flex items-center justify-center">
              <div className="flex items-center gap-2.5 px-4 py-2.5 rounded-xl bg-white border border-slate-200 text-blue-600 text-sm shadow-lg font-medium">
                <RefreshCw className="w-4 h-4 animate-spin text-blue-600" />
                <span>Running Haversine DBSCAN Spatial Clustering...</span>
              </div>
            </div>
          )}

          {/* Basemap Switcher Toolbar */}
          <div className="absolute top-3 right-3 z-[400] flex items-center bg-white/95 backdrop-blur-md border border-slate-200 rounded-lg p-1 shadow-md gap-1">
            {Object.values(BASE_MAPS).map((b) => (
              <button
                key={b.id}
                type="button"
                onClick={() => setBaseMap(b.id)}
                className={`px-2.5 py-1 text-xs rounded-md font-medium transition ${
                  baseMap === b.id
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'text-slate-700 hover:text-slate-900 hover:bg-slate-100'
                }`}
              >
                {b.name}
              </button>
            ))}
          </div>

          <MapContainer
            center={NAGPUR_CENTER}
            zoom={9}
            scrollWheelZoom={true}
            className="h-full w-full"
          >
            <TileLayer
              key={baseMap}
              attribution={BASE_MAPS[baseMap].attribution}
              url={BASE_MAPS[baseMap].url}
              maxZoom={BASE_MAPS[baseMap].maxZoom || 19}
            />
            <MapFlyTo target={mapTarget} />

            {/* Render Corridor Polygons from GeoJSON */}
            {hotspotData?.geojson?.features && (
              <GeoJSON
                key={`geojson-${category}-${severity}-${epsKm}-${minSamples}-${targetType}`}
                data={{
                  type: 'FeatureCollection',
                  features: hotspotData.geojson.features.filter(
                    (f) => f.properties?.feature_type === 'hotspot_boundary'
                  ),
                }}
                style={geojsonPolygonStyle}
                onEachFeature={(feature, layer) => {
                  if (feature.properties) {
                    const p = feature.properties;
                    layer.bindPopup(`
                      <div style="font-family: sans-serif; font-size: 12px; color: #0f172a; padding: 2px;">
                        <strong style="font-size: 13px; color: #1e293b;">${p.name}</strong><br/>
                        <span style="color: #64748b;">Sector: </span><b>${p.sector}</b><br/>
                        <span style="color: #64748b;">Incidents: </span><b>${p.point_count} points</b><br/>
                        <span style="color: #64748b;">Surface Area: </span><b>${p.area_sq_km} km²</b><br/>
                        <span style="color: #64748b;">Critical/High Severity: </span><b style="color: #dc2626;">${p.high_severity_pct}%</b>
                      </div>
                    `);
                  }
                }}
              />
            )}

            {/* Render Clustered & Isolated Points */}
            {hotspotData?.geojson?.features &&
              hotspotData.geojson.features
                .filter((f) => f.geometry.type === 'Point')
                .map((feature, idx) => {
                  const p = feature.properties;
                  const [lng, lat] = feature.geometry.coordinates;
                  const isClustered = p.is_clustered;
                  const isComplaint = p.origin === 'complaint_location';

                  const markerColor = isClustered ? p.color || '#2563eb' : '#94a3b8';
                  const markerRadius = isClustered ? 6 : 4;
                  const fillOpacity = isClustered ? 0.85 : 0.45;

                  return (
                    <CircleMarker
                      key={`pt-${idx}-${lat}-${lng}`}
                      center={[lat, lng]}
                      radius={markerRadius}
                      pathOptions={{
                        color: isComplaint ? '#ffffff' : '#0f172a',
                        weight: isComplaint ? 1.5 : 1,
                        fillColor: markerColor,
                        fillOpacity: fillOpacity,
                      }}
                    >
                      <Popup>
                        <div className="p-1 space-y-1.5 text-xs text-slate-800">
                          <div className="flex items-center justify-between gap-2 border-b border-slate-200 pb-1">
                            <span className="font-bold text-slate-900 text-xs">
                              {p.title || p.category}
                            </span>
                            <span
                              className="px-1.5 py-0.5 rounded text-[10px] font-mono font-semibold"
                              style={{ backgroundColor: `${p.color}15`, color: p.color }}
                            >
                              {p.category}
                            </span>
                          </div>

                          <div className="text-[11px] space-y-0.5 text-slate-600">
                            <div><strong>Type: </strong>{isComplaint ? 'Field Citizen Complaint' : 'Census Village Centroid'}</div>
                            <div><strong>Village: </strong>{p.village_name} ({p.taluka_name})</div>
                            <div><strong>Severity: </strong><span className="font-semibold text-rose-600">{p.severity}</span></div>
                            {isClustered ? (
                              <div className="text-emerald-700 font-semibold">
                                Part of Cluster #{p.cluster_label + 1}
                              </div>
                            ) : (
                              <div className="text-slate-500 italic">Isolated Deficit (Noise)</div>
                            )}
                          </div>

                          {p.text && (
                            <div className="mt-1 p-1.5 rounded bg-slate-100 text-[10px] text-slate-700 italic border border-slate-200">
                              "{p.text}"
                            </div>
                          )}

                          {p.village_id && setSelectedVillage && (
                            <button
                              onClick={() => {
                                setSelectedVillage({ id: p.village_id, village_name: p.village_name });
                                if (setActiveTab) setActiveTab('village-detail');
                              }}
                              className="mt-2 w-full text-center text-xs font-semibold text-blue-600 hover:text-blue-800 bg-blue-50 py-1 rounded border border-blue-200"
                            >
                              Inspect Village Profile &rarr;
                            </button>
                          )}
                        </div>
                      </Popup>
                    </CircleMarker>
                  );
                })}
          </MapContainer>

          {/* Map Legend Overlay */}
          <div className="absolute bottom-4 left-4 z-[400] bg-white/95 backdrop-blur border border-slate-200 rounded-xl p-3 text-xs space-y-2 shadow-lg max-w-xs">
            <p className="font-bold text-slate-900 text-[11px] uppercase tracking-wider flex items-center gap-1.5">
              <Layers className="w-3.5 h-3.5 text-blue-600" />
              GIS Spatial Legend
            </p>
            <div className="grid grid-cols-2 gap-x-3 gap-y-1 text-[11px]">
              <div className="flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-full border-2 border-white bg-blue-600 shadow-xs"></span>
                <span className="text-slate-700">Complaint Loc.</span>
              </div>
              <div className="flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-full border border-slate-800 bg-emerald-600"></span>
                <span className="text-slate-700">Village Centroid</span>
              </div>
              <div className="flex items-center gap-1.5">
                <span className="w-3 h-1.5 rounded bg-blue-500/20 border border-blue-500 border-dashed"></span>
                <span className="text-slate-700">Corridor Polygon</span>
              </div>
              <div className="flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-slate-400 opacity-60"></span>
                <span className="text-slate-500">Isolated Noise</span>
              </div>
            </div>
            <div className="pt-1.5 border-t border-slate-100 flex flex-wrap gap-1">
              {Object.entries(SECTOR_CONFIG).slice(0, 6).map(([sec, cfg]) => (
                <span
                  key={sec}
                  className="inline-flex items-center gap-1 text-[9px] px-1.5 py-0.5 rounded font-mono font-medium"
                  style={{ backgroundColor: `${cfg.color}15`, color: cfg.color }}
                >
                  <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: cfg.color }}></span>
                  {sec}
                </span>
              ))}
            </div>
          </div>
        </div>

        {/* Hotspots Corridor Drawer & Detail Sidebar */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm flex flex-col justify-between h-[620px]">
          <div className="space-y-3 overflow-hidden flex flex-col">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200">
              <div>
                <h3 className="text-base font-bold text-slate-900">Identified Corridors</h3>
                <p className="text-xs text-slate-500">
                  {hotspotData?.clusters_count || 0} spatial clusters found
                </p>
              </div>
              <span className="px-2.5 py-1 rounded-full text-xs font-mono font-bold bg-blue-50 text-blue-700 border border-blue-200">
                &epsilon; = {epsKm}km
              </span>
            </div>

            {/* Informative Empty State */}
            {hotspotData?.empty_state?.is_empty ? (
              <div className="p-6 rounded-xl bg-amber-50 border border-amber-200 text-center space-y-3 my-auto">
                <div className="w-10 h-10 rounded-full bg-amber-100 border border-amber-200 flex items-center justify-center mx-auto text-amber-700">
                  <AlertCircle className="w-5 h-5" />
                </div>
                <div>
                  <h4 className="text-sm font-bold text-slate-900">No Spatial Corridors Detected</h4>
                  <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">
                    {hotspotData?.empty_state?.reason || 'No clusters meet the active density thresholds.'}
                  </p>
                </div>
                <div className="p-3 rounded-lg bg-white border border-amber-200 text-[11px] text-slate-700 text-left space-y-1">
                  <strong className="text-amber-800 block">Recommended Adjustment:</strong>
                  <p>{hotspotData?.empty_state?.suggestion || 'Broaden sector filter or increase radius.'}</p>
                </div>
                <button
                  onClick={resetFilters}
                  className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-xs font-semibold text-white transition shadow-sm"
                >
                  Reset All Filters to Defaults
                </button>
              </div>
            ) : (
              /* Hotspots List */
              <div className="space-y-3 overflow-y-auto pr-1 flex-1">
                {hotspotData?.clusters?.map((c) => {
                  const cfg = SECTOR_CONFIG[c.sector] || SECTOR_CONFIG['Multi-Sector'];
                  const isSelected = selectedCluster?.cluster_id === c.cluster_id;

                  return (
                    <div
                      key={c.cluster_id}
                      onClick={() => handleFocusCluster(c)}
                      className={`p-3.5 rounded-xl border transition cursor-pointer space-y-2.5 ${
                        isSelected
                          ? 'bg-blue-50/50 border-blue-500 shadow-sm ring-1 ring-blue-500/30'
                          : 'bg-white border-slate-200 hover:border-slate-300 hover:bg-slate-50/60'
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span
                            className="w-3 h-3 rounded-full shrink-0"
                            style={{ backgroundColor: c.color }}
                          ></span>
                          <div>
                            <span className="text-[10px] font-mono text-slate-500 uppercase">
                              {c.cluster_code}
                            </span>
                            <h4 className="text-xs font-bold text-slate-900 line-clamp-1">{c.name}</h4>
                          </div>
                        </div>
                        <span
                          className={`text-[10px] px-2 py-0.5 rounded-full font-semibold border ${cfg.bg} ${cfg.text} ${cfg.border}`}
                        >
                          {c.sector}
                        </span>
                      </div>

                      {/* Cluster Metrics Grid */}
                      <div className="grid grid-cols-3 gap-2 text-[11px] bg-slate-50 p-2 rounded-lg border border-slate-200">
                        <div>
                          <span className="text-slate-500 block text-[10px]">Points:</span>
                          <strong className="text-slate-900 font-bold">{c.point_count}</strong>
                        </div>
                        <div>
                          <span className="text-slate-500 block text-[10px]">Area:</span>
                          <strong className="text-emerald-700 font-bold">{c.area_sq_km} km²</strong>
                        </div>
                        <div>
                          <span className="text-slate-500 block text-[10px]">Critical/High:</span>
                          <strong className="text-rose-700 font-bold">{c.high_severity_pct}%</strong>
                        </div>
                      </div>

                      {/* Villages in cluster */}
                      <div className="space-y-1">
                        <span className="text-[10px] text-slate-500 font-medium block">Villages in Corridor:</span>
                        <div className="flex flex-wrap gap-1">
                          {c.villages?.map((vName, idx) => (
                            <span
                              key={idx}
                              className="px-1.5 py-0.5 rounded text-[10px] bg-slate-100 text-slate-700 border border-slate-200 font-mono"
                            >
                              {vName}
                            </span>
                          ))}
                        </div>
                      </div>

                      {/* Administrative Action */}
                      <div className="p-2 rounded bg-amber-50/60 border border-amber-200/80 text-[10px] text-slate-700 leading-relaxed">
                        <span className="text-amber-800 font-bold block mb-0.5">Recommended Intervention:</span>
                        {c.recommended_action}
                      </div>

                      <div className="flex justify-end pt-1">
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            handleFocusCluster(c);
                          }}
                          className="text-[11px] font-semibold text-blue-600 hover:text-blue-800 flex items-center gap-1"
                        >
                          <Compass className="w-3 h-3" />
                          Focus on Map &rarr;
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* DBSCAN Parameter Reference Footer */}
          <div className="pt-3 border-t border-slate-200 text-[11px] text-slate-500 space-y-1">
            <div className="flex items-center gap-1.5 text-blue-600 font-semibold">
              <Sliders className="w-3.5 h-3.5" />
              <span>Spatial Density Methodology:</span>
            </div>
            <p className="text-[10px] text-slate-600 leading-relaxed">
              DBSCAN groups contiguous points within great-circle Haversine radius ({epsKm} km). Clusters of size &ge; {minSamples} identify systemic infrastructure deficit corridors suitable for multi-village scheme packaging.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
