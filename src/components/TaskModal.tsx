import { useTaskStore } from '@/store/taskStore';
import { TaskPriority, TaskStatus } from '@/types/task';
import { X, Calendar, Flag } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { useState, useEffect } from 'react';

export default function TaskModal() {
  const { modalOpen, editingTask, closeModal, addTask, updateTask } = useTaskStore();

  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [priority, setPriority] = useState<TaskPriority>('medium');
  const [status, setStatus] = useState<TaskStatus>('todo');
  const [dueDate, setDueDate] = useState('');

  useEffect(() => {
    if (editingTask) {
      setTitle(editingTask.title);
      setDescription(editingTask.description);
      setPriority(editingTask.priority);
      setStatus(editingTask.status);
      setDueDate(editingTask.dueDate || '');
    } else {
      setTitle('');
      setDescription('');
      setPriority('medium');
      setStatus('todo');
      setDueDate('');
    }
  }, [editingTask, modalOpen]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;

    if (editingTask) {
      updateTask(editingTask.id, {
        title: title.trim(),
        description: description.trim(),
        priority,
        status,
        dueDate: dueDate || null,
      });
    } else {
      addTask({
        title: title.trim(),
        description: description.trim(),
        priority,
        status,
        dueDate: dueDate || null,
      });
    }

    closeModal();
  };

  const priorities: { value: TaskPriority; label: string; color: string }[] = [
    { value: 'high', label: '高', color: 'bg-clay-100 text-clay-400 border-clay-200' },
    { value: 'medium', label: '中', color: 'bg-sage-100 text-sage-400 border-sage-200' },
    { value: 'low', label: '低', color: 'bg-mist-100 text-mist-400 border-mist-200' },
  ];

  const statuses: { value: TaskStatus; label: string; color: string }[] = [
    { value: 'todo', label: '待办', color: 'bg-clay-100 text-clay-400 border-clay-200' },
    { value: 'in-progress', label: '进行中', color: 'bg-sage-100 text-sage-400 border-sage-200' },
    { value: 'done', label: '已完成', color: 'bg-forest-50 text-forest-300 border-forest-100' },
  ];

  return (
    <AnimatePresence>
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="absolute inset-0 bg-forest-500/30 backdrop-blur-sm"
            onClick={closeModal}
          />

          <motion.div
            initial={{ opacity: 0, scale: 0.95, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: 20 }}
            transition={{ duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
            className="relative w-full max-w-lg bg-white rounded-3xl shadow-soft-xl overflow-hidden"
          >
            <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-forest-300 via-sage-300 to-clay-200" />

            <form onSubmit={handleSubmit}>
              <div className="p-6 md:p-8">
                <div className="flex items-center justify-between mb-6">
                  <h2 className="font-display text-xl font-semibold text-forest-400">
                    {editingTask ? '编辑任务' : '添加新任务'}
                  </h2>
                  <button
                    type="button"
                    onClick={closeModal}
                    className="p-2 rounded-xl text-forest-300/50 hover:text-forest-400 hover:bg-sand-100 transition-colors"
                  >
                    <X size={20} strokeWidth={2} />
                  </button>
                </div>

                <div className="space-y-5">
                  <div>
                    <label className="block text-sm font-medium text-forest-400 mb-2">
                      任务标题
                    </label>
                    <input
                      type="text"
                      value={title}
                      onChange={(e) => setTitle(e.target.value)}
                      placeholder="输入任务标题..."
                      className="w-full px-4 py-3 bg-sand-50/50 border border-sand-200/50 rounded-xl text-forest-400 placeholder:text-forest-300/40 focus:outline-none focus:ring-2 focus:ring-forest-300/20 focus:border-forest-300/30 transition-all text-sm"
                      autoFocus
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-forest-400 mb-2">
                      任务描述
                    </label>
                    <textarea
                      value={description}
                      onChange={(e) => setDescription(e.target.value)}
                      placeholder="添加任务描述（可选）..."
                      rows={3}
                      className="w-full px-4 py-3 bg-sand-50/50 border border-sand-200/50 rounded-xl text-forest-400 placeholder:text-forest-300/40 focus:outline-none focus:ring-2 focus:ring-forest-300/20 focus:border-forest-300/30 transition-all text-sm resize-none"
                    />
                  </div>

                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="flex items-center gap-1.5 text-sm font-medium text-forest-400 mb-2">
                        <Flag size={14} strokeWidth={2} />
                        优先级
                      </label>
                      <div className="flex gap-1.5 p-1 bg-sand-50/50 rounded-xl border border-sand-200/30">
                        {priorities.map((p) => (
                          <button
                            key={p.value}
                            type="button"
                            onClick={() => setPriority(p.value)}
                            className={`flex-1 py-2 text-xs font-medium rounded-lg transition-all duration-200 border ${
                              priority === p.value
                                ? `${p.color} shadow-soft`
                                : 'bg-transparent text-forest-300/50 border-transparent hover:text-forest-400'
                            }`}
                          >
                            {p.label}
                          </button>
                        ))}
                      </div>
                    </div>

                    <div>
                      <label className="flex items-center gap-1.5 text-sm font-medium text-forest-400 mb-2">
                        <Calendar size={14} strokeWidth={2} />
                        截止日期
                      </label>
                      <input
                        type="date"
                        value={dueDate}
                        onChange={(e) => setDueDate(e.target.value)}
                        className="w-full px-3 py-2.5 bg-sand-50/50 border border-sand-200/50 rounded-xl text-sm text-forest-400 focus:outline-none focus:ring-2 focus:ring-forest-300/20 focus:border-forest-300/30 transition-all"
                      />
                    </div>
                  </div>

                  {editingTask && (
                    <div>
                      <label className="block text-sm font-medium text-forest-400 mb-2">
                        任务状态
                      </label>
                      <div className="flex gap-1.5 p-1 bg-sand-50/50 rounded-xl border border-sand-200/30">
                        {statuses.map((s) => (
                          <button
                            key={s.value}
                            type="button"
                            onClick={() => setStatus(s.value)}
                            className={`flex-1 py-2 text-xs font-medium rounded-lg transition-all duration-200 border ${
                              status === s.value
                                ? `${s.color} shadow-soft`
                                : 'bg-transparent text-forest-300/50 border-transparent hover:text-forest-400'
                            }`}
                          >
                            {s.label}
                          </button>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>

              <div className="px-6 md:px-8 pb-6 md:pb-8 flex gap-3">
                <button
                  type="button"
                  onClick={closeModal}
                  className="flex-1 py-3 bg-sand-100 text-forest-300 rounded-xl font-medium hover:bg-sand-200/70 transition-colors text-sm"
                >
                  取消
                </button>
                <button
                  type="submit"
                  disabled={!title.trim()}
                  className="flex-1 py-3 bg-forest-400 text-white rounded-xl font-medium hover:bg-forest-500 transition-colors text-sm disabled:opacity-50 disabled:cursor-not-allowed shadow-soft"
                >
                  {editingTask ? '保存修改' : '添加任务'}
                </button>
              </div>
            </form>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
}
