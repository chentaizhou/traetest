import { useTaskStore } from '@/store/taskStore';
import { Plus, CheckCircle2, Clock, ListTodo, AlertCircle } from 'lucide-react';
import { motion } from 'framer-motion';

export default function Header() {
  const { openModal, getStats } = useTaskStore();
  const stats = getStats();

  const statItems = [
    { label: '待办', value: stats.todo, icon: ListTodo, color: 'text-clay-300', bg: 'bg-clay-100' },
    { label: '进行中', value: stats.inProgress, icon: Clock, color: 'text-sage-400', bg: 'bg-sage-100' },
    { label: '已完成', value: stats.done, icon: CheckCircle2, color: 'text-forest-300', bg: 'bg-forest-50' },
    { label: '今日截止', value: stats.today, icon: AlertCircle, color: 'text-mist-400', bg: 'bg-mist-100' },
  ];

  return (
    <motion.header
      initial={{ opacity: 0, y: -20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
      className="relative overflow-hidden"
    >
      <div className="absolute inset-0 bg-gradient-to-br from-forest-400/5 via-sand-100 to-sand-200/50" />
      <div className="absolute -top-24 -right-24 w-64 h-64 bg-forest-300/10 rounded-full blur-3xl" />
      <div className="absolute -bottom-12 -left-12 w-48 h-48 bg-clay-200/20 rounded-full blur-3xl" />

      <div className="relative px-6 py-8 md:px-10 md:py-10">
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-6">
          <div>
            <motion.h1
              className="font-display text-3xl md:text-4xl font-semibold text-forest-400 tracking-tight"
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.5, delay: 0.1 }}
            >
              日常事务
            </motion.h1>
            <motion.p
              className="mt-2 text-sm text-forest-300/70 font-medium"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ duration: 0.5, delay: 0.2 }}
            >
              专注当下，有条不紊地完成每一件事
            </motion.p>
          </div>

          <motion.button
            whileHover={{ scale: 1.03, y: -1 }}
            whileTap={{ scale: 0.97 }}
            onClick={() => openModal()}
            className="inline-flex items-center gap-2 px-6 py-3 bg-forest-400 text-white rounded-full font-medium shadow-soft-lg hover:shadow-soft-xl transition-all duration-300 hover:bg-forest-500"
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.4, delay: 0.3 }}
          >
            <Plus size={18} strokeWidth={2.5} />
            添加任务
          </motion.button>
        </div>

        <motion.div
          className="mt-8 grid grid-cols-2 md:grid-cols-4 gap-4"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.3 }}
        >
          {statItems.map((item, index) => (
            <motion.div
              key={item.label}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4, delay: 0.4 + index * 0.1 }}
              whileHover={{ y: -2 }}
              className="bg-white/70 backdrop-blur-sm rounded-2xl p-4 shadow-soft border border-white/50"
            >
              <div className="flex items-center gap-3">
                <div className={`p-2.5 rounded-xl ${item.bg}`}>
                  <item.icon size={20} className={item.color} strokeWidth={2} />
                </div>
                <div>
                  <div className="text-2xl font-display font-semibold text-forest-400">
                    {item.value}
                  </div>
                  <div className="text-xs text-forest-300/60 font-medium mt-0.5">
                    {item.label}
                  </div>
                </div>
              </div>
            </motion.div>
          ))}
        </motion.div>

        <motion.div
          className="mt-6"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.5, delay: 0.6 }}
        >
          <div className="flex items-center justify-between text-xs text-forest-300/60 mb-2 font-medium">
            <span>完成进度</span>
            <span>{stats.completionRate}%</span>
          </div>
          <div className="h-2 bg-sand-200/50 rounded-full overflow-hidden">
            <motion.div
              className="h-full bg-gradient-to-r from-forest-300 to-forest-400 rounded-full"
              initial={{ width: 0 }}
              animate={{ width: `${stats.completionRate}%` }}
              transition={{ duration: 1, delay: 0.7, ease: [0.16, 1, 0.3, 1] }}
            />
          </div>
        </motion.div>
      </div>
    </motion.header>
  );
}
