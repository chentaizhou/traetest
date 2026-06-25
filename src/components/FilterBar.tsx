import { useTaskStore } from '@/store/taskStore';
import { Search, Filter, ArrowUpDown } from 'lucide-react';
import { FilterPriority, SortBy, PRIORITY_LABELS } from '@/types/task';
import { motion } from 'framer-motion';

export default function FilterBar() {
  const { filterPriority, sortBy, searchQuery, setFilterPriority, setSortBy, setSearchQuery } = useTaskStore();

  const priorities: FilterPriority[] = ['all', 'high', 'medium', 'low'];
  const priorityLabels: Record<FilterPriority, string> = {
    all: '全部',
    high: '高优先级',
    medium: '中优先级',
    low: '低优先级',
  };

  const sortOptions: { value: SortBy; label: string }[] = [
    { value: 'createdAt', label: '创建时间' },
    { value: 'dueDate', label: '截止日期' },
    { value: 'priority', label: '优先级' },
  ];

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay: 0.2 }}
      className="px-6 md:px-10 py-4"
    >
      <div className="flex flex-col md:flex-row md:items-center gap-4">
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-forest-300/50" size={18} strokeWidth={2} />
          <input
            type="text"
            placeholder="搜索任务..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-11 pr-4 py-2.5 bg-white rounded-xl border border-sand-200/50 focus:border-forest-300/30 focus:outline-none focus:ring-2 focus:ring-forest-300/10 transition-all text-sm text-forest-400 placeholder:text-forest-300/40"
          />
        </div>

        <div className="flex items-center gap-3 flex-wrap">
          <div className="flex items-center gap-1.5 p-1 bg-white rounded-xl border border-sand-200/50">
            <Filter size={16} className="ml-2 text-forest-300/50" strokeWidth={2} />
            {priorities.map((p) => (
              <button
                key={p}
                onClick={() => setFilterPriority(p)}
                className={`px-3 py-1.5 text-xs font-medium rounded-lg transition-all duration-200 ${
                  filterPriority === p
                    ? 'bg-forest-400 text-white shadow-soft'
                    : 'text-forest-300/70 hover:text-forest-400 hover:bg-sand-100'
                }`}
              >
                {priorityLabels[p]}
              </button>
            ))}
          </div>

          <div className="relative">
            <ArrowUpDown size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-forest-300/50" strokeWidth={2} />
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as SortBy)}
              className="pl-9 pr-8 py-2.5 bg-white rounded-xl border border-sand-200/50 text-sm text-forest-400 font-medium appearance-none cursor-pointer focus:outline-none focus:ring-2 focus:ring-forest-300/10 focus:border-forest-300/30 transition-all"
            >
              {sortOptions.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>
    </motion.div>
  );
}
