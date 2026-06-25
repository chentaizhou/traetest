import { useTaskStore } from '@/store/taskStore';
import { Task } from '@/types/task';
import { Calendar, Edit2, Trash2, Check } from 'lucide-react';
import { motion } from 'framer-motion';
import { useSortable } from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';

interface TaskCardProps {
  task: Task;
  index: number;
}

const priorityColors = {
  high: {
    bar: 'bg-clay-300',
    badge: 'bg-clay-100 text-clay-400',
    dot: 'bg-clay-300',
  },
  medium: {
    bar: 'bg-sage-300',
    badge: 'bg-sage-100 text-sage-400',
    dot: 'bg-sage-300',
  },
  low: {
    bar: 'bg-mist-300',
    badge: 'bg-mist-100 text-mist-400',
    dot: 'bg-mist-300',
  },
};

export default function TaskCard({ task, index }: TaskCardProps) {
  const { toggleTaskStatus, deleteTask, openModal } = useTaskStore();
  const colors = priorityColors[task.priority];

  const {
    attributes,
    listeners,
    setNodeRef,
    transform,
    transition,
    isDragging,
  } = useSortable({ id: task.id });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
    zIndex: isDragging ? 50 : 'auto',
  };

  const isOverdue = task.dueDate
    ? new Date(task.dueDate) < new Date(new Date().toDateString()) && task.status !== 'done'
    : false;

  const formattedDate = task.dueDate
    ? new Date(task.dueDate).toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' })
    : null;

  const handleCheck = (e: React.MouseEvent) => {
    e.stopPropagation();
    toggleTaskStatus(task.id);
  };

  const handleEdit = (e: React.MouseEvent) => {
    e.stopPropagation();
    openModal(task);
  };

  const handleDelete = (e: React.MouseEvent) => {
    e.stopPropagation();
    deleteTask(task.id);
  };

  return (
    <motion.div
      ref={setNodeRef}
      style={style}
      {...attributes}
      {...listeners}
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: isDragging ? 0.85 : 1, y: 0 }}
      transition={{ duration: 0.3, delay: index * 0.05, ease: [0.16, 1, 0.3, 1] }}
      whileHover={{ y: -3 }}
      className={`relative group bg-white rounded-2xl shadow-soft hover:shadow-soft-lg transition-all duration-300 cursor-grab active:cursor-grabbing overflow-hidden ${
        task.status === 'done' ? 'opacity-70' : ''
      }`}
    >
      <div className={`absolute left-0 top-0 bottom-0 w-1.5 ${colors.bar}`} />

      <div className="p-4 pl-5">
        <div className="flex items-start gap-3">
          <motion.button
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.95 }}
            onClick={handleCheck}
            className={`mt-0.5 flex-shrink-0 w-5 h-5 rounded-full border-2 flex items-center justify-center transition-all duration-300 ${
              task.status === 'done'
                ? 'bg-forest-400 border-forest-400 text-white'
                : 'border-sand-300 hover:border-forest-300'
            }`}
          >
            {task.status === 'done' && (
              <motion.div
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                transition={{ type: 'spring', stiffness: 500, damping: 20 }}
              >
                <Check size={12} strokeWidth={3} />
              </motion.div>
            )}
          </motion.button>

          <div className="flex-1 min-w-0">
            <h3
              className={`font-semibold text-sm text-forest-400 leading-snug ${
                task.status === 'done' ? 'line-through text-forest-300/50' : ''
              }`}
            >
              {task.title}
            </h3>
            {task.description && (
              <p className="mt-1.5 text-xs text-forest-300/60 line-clamp-2 leading-relaxed">
                {task.description}
              </p>
            )}

            <div className="mt-3 flex items-center gap-3 flex-wrap">
              <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${colors.badge}`}>
                <span className={`w-1.5 h-1.5 rounded-full ${colors.dot}`} />
                {task.priority === 'high' ? '高' : task.priority === 'medium' ? '中' : '低'}
              </span>

              {formattedDate && (
                <span
                  className={`inline-flex items-center gap-1 text-xs font-medium ${
                    isOverdue ? 'text-clay-400' : 'text-forest-300/50'
                  }`}
                >
                  <Calendar size={12} strokeWidth={2} />
                  {formattedDate}
                  {isOverdue && ' · 已逾期'}
                </span>
              )}
            </div>
          </div>

          <div className="flex flex-col gap-1 opacity-0 group-hover:opacity-100 transition-opacity duration-200">
            <button
              onClick={handleEdit}
              className="p-1.5 rounded-lg text-forest-300/50 hover:text-forest-400 hover:bg-sand-100 transition-colors"
            >
              <Edit2 size={14} strokeWidth={2} />
            </button>
            <button
              onClick={handleDelete}
              className="p-1.5 rounded-lg text-forest-300/50 hover:text-clay-400 hover:bg-clay-100/50 transition-colors"
            >
              <Trash2 size={14} strokeWidth={2} />
            </button>
          </div>
        </div>
      </div>
    </motion.div>
  );
}
