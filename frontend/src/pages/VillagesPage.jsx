import React, { useState, useEffect } from 'react';
import {
  Building2,
  Eye,
  Brain,
  Sparkles,
  RefreshCw,
  Download,
  FileSpreadsheet
} from 'lucide-react';
import PriorityBadge from '../components/PriorityBadge';
import SearchBar from '../components/SearchBar';
import FilterPanel, { NAGPUR_TALUKAS } from '../components/FilterPanel';
import DataTable from '../components/DataTable';
import { getVillages, getTalukas } from '../services/api';

export default function VillagesPage({ setSelectedVillage, setActiveTab }) {
  const [villages, setVillages] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(true);

  // Filters & Search
  const [searchQuery, setSearchQuery] = useState('');
  const [filters, setFilters] = useState({
    taluka: 'All',
    priority: 'All',
    inhabited: 'All',
  });
  const [sortBy, setSortBy] = useState('predicted_priority_score');
  const [order, setOrder] = useState('desc');

  // Pagination
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(15);

  useEffect(() => {
    fetchVillages();
  }, [filters, searchQuery, sortBy, order, page, pageSize]);

  const fetchVillages = async () => {
    setLoading(true);
    try {
      const is_inhabited_param =
        filters.inhabited === 'inhabited' ? true : filters.inhabited === 'uninhabited' ? false : undefined;

      const res = await getVillages({
        taluka: filters.taluka,
        priority: filters.priority,
        is_inhabited: is_inhabited_param,
        search: searchQuery,
        sort_by: sortBy,
        order: order,
        page: page,
        limit: pageSize,
        paginated: true,
      });

      if (res.data && res.data.items) {
        setVillages(res.data.items);
        setTotalCount(res.data.total || res.data.items.length);
      } else if (Array.isArray(res.data)) {
        setVillages(res.data);
        setTotalCount(res.data.length);
      }
    } catch (err) {
      console.error('Failed to fetch villages:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleFilterChange = (key, value) => {
    setFilters((prev) => ({ ...prev, [key]: value }));
    setPage(1);
  };

  const handleResetFilters = () => {
    setFilters({ taluka: 'All', priority: 'All', inhabited: 'All' });
    setSearchQuery('');
    setPage(1);
  };

  const handleSort = (field) => {
    if (sortBy === field) {
      setOrder(order === 'desc' ? 'asc' : 'desc');
    } else {
      setSortBy(field);
      setOrder('desc');
    }
  };

  const handleInspect = (village) => {
    if (setSelectedVillage) setSelectedVillage(village);
    if (setActiveTab) setActiveTab('village-detail');
  };

  const handleOpenShap = (e, village) => {
    e.stopPropagation();
    if (setSelectedVillage) setSelectedVillage(village);
    if (setActiveTab) setActiveTab('explainability');
  };

  const handleOpenSim = (e, village) => {
    e.stopPropagation();
    if (setSelectedVillage) setSelectedVillage(village);
    if (setActiveTab) setActiveTab('simulation');
  };

  const columns = [
    {
      key: 'village_code',
      label: 'Census Code',
      width: 'w-24',
      render: (v) => <span className="font-mono text-blue-600 font-semibold">#{v.village_code}</span>,
    },
    {
      key: 'village_name',
      label: 'Village Name',
      sortable: true,
      render: (v) => (
        <div>
          <strong className="text-slate-900 block hover:text-blue-600 transition-colors">{v.village_name}</strong>
          <span className="text-[10px] text-slate-500">
            {v.is_inhabited ? 'Inhabited Rural' : 'Uninhabited'}
          </span>
        </div>
      ),
    },
    {
      key: 'sub_district',
      label: 'Taluka',
      sortable: true,
      render: (v) => v.sub_district || v.taluka_name,
    },
    {
      key: 'total_population',
      label: 'Population',
      align: 'right',
      sortable: true,
      render: (v) => (
        <span className="font-mono text-slate-700">
          {(v.demographics?.population_total ?? v.total_population ?? 0).toLocaleString()}
        </span>
      ),
    },
    {
      key: 'literacy_rate',
      label: 'Literacy %',
      align: 'right',
      sortable: true,
      render: (v) => {
        const lit = v.demographics?.literacy_rate ?? v.literacy_rate ?? 0;
        return <span className="text-emerald-600 font-medium">{lit.toFixed(1)}%</span>;
      },
    },
    {
      key: 'water_status',
      label: 'Piped Water',
      align: 'center',
      render: (v) => {
        const treated = v.amenities?.tap_water_treated;
        return (
          <span
            className={`px-2 py-0.5 rounded text-[10px] font-semibold ${treated ? 'bg-emerald-50 text-emerald-700 border border-emerald-200' : 'bg-rose-50 text-rose-700 border border-rose-200'
              }`}
          >
            {treated ? 'Treated' : 'Deficit'}
          </span>
        );
      },
    },
    {
      key: 'road_status',
      label: 'Road Access',
      align: 'center',
      render: (v) => {
        const pucca = v.amenities?.pucca_road;
        return (
          <span
            className={`px-2 py-0.5 rounded text-[10px] font-semibold ${pucca ? 'bg-emerald-50 text-emerald-700 border border-emerald-200' : 'bg-rose-50 text-rose-700 border border-rose-200'
              }`}
          >
            {pucca ? 'Pucca' : 'Kutcha'}
          </span>
        );
      },
    },
    {
      key: 'predicted_priority_score',
      label: 'Deficit Priority',
      sortable: true,
      align: 'center',
      render: (v) => (
        <PriorityBadge category={v.priority_category || 'Medium'} score={v.predicted_priority_score} />
      ),
    },
    {
      key: 'actions',
      label: 'Actions',
      align: 'right',
      render: (v) => (
        <div className="flex items-center justify-end gap-1.5" onClick={(e) => e.stopPropagation()}>
          <button
            onClick={() => handleInspect(v)}
            className="p-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-600 hover:text-slate-900 border border-slate-200 transition"
            title="Inspect Details"
          >
            <Eye className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={(e) => handleOpenShap(e, v)}
            className="p-1.5 rounded-lg bg-blue-50 hover:bg-blue-600 text-blue-600 hover:text-white border border-blue-200 transition"
            title="SHAP Explainability"
          >
            <Brain className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={(e) => handleOpenSim(e, v)}
            className="p-1.5 rounded-lg bg-emerald-50 hover:bg-emerald-600 text-emerald-600 hover:text-white border border-emerald-200 transition"
            title="What-If Simulator"
          >
            <Sparkles className="w-3.5 h-3.5" />
          </button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 tracking-tight">Nagpur Rural Village Directory</h2>
          <p className="text-xs text-slate-500 mt-1">
            Census 2011 Verified Rural Dataset • {totalCount.toLocaleString()} Villages Evaluated across 13 Talukas
          </p>
        </div>

        <div className="flex items-center gap-2">
          <a
            href="/api/reports/export/csv"
            download
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-white hover:bg-slate-50 border border-slate-200 text-xs text-slate-700 hover:text-slate-900 shadow-sm transition"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Export CSV</span>
          </a>
          <button
            onClick={fetchVillages}
            className="p-2 rounded-lg bg-white hover:bg-slate-50 border border-slate-200 text-slate-700 hover:text-slate-900 shadow-sm transition"
            title="Refresh Directory"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Search & Filter Controls */}
      <div className="space-y-3">
        <SearchBar
          value={searchQuery}
          onChange={(val) => {
            setSearchQuery(val);
            setPage(1);
          }}
          placeholder="Search by village name or 6-digit Census code..."
        />

        <FilterPanel
          filters={filters}
          onChange={handleFilterChange}
          onReset={handleResetFilters}
          showSector={false}
          showPriority={true}
          showInhabited={true}
        />
      </div>

      {/* Villages Data Table */}
      <DataTable
        columns={columns}
        data={villages}
        loading={loading}
        sortBy={sortBy}
        sortOrder={order}
        onSort={handleSort}
        onRowClick={handleInspect}
        pagination={{
          page: page,
          pageSize: pageSize,
          totalItems: totalCount,
          onPageChange: (newPage) => setPage(newPage),
          onPageSizeChange: (newSize) => {
            setPageSize(newSize);
            setPage(1);
          },
        }}
        rowKey="id"
        emptyTitle="No Villages Found"
        emptyDescription="No rural villages matched your search or filter combination. Try resetting your filters."
      />
    </div>
  );
}
