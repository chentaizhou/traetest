import { useDroppable } from '@dnd-kit/core';
import { SortableContext, verticalListSortingStrategy } from '@dnd-kit/sortable';
import { TaskStatus, STATUS_LABELS } from '@/types/task';
import TaskCard from './TaskCard';
import { Task } from '@/types/task';
import { motion } from 'framer-motion';

interface KanbanColumnProps {
  status: TaskStatus;
  tasks: Task[];
  delay?: number;
}

const statusColors: Record<TaskStatus, { bg: string; text: string; accent: string; dot: string }> = {
  'todo': {
    bg: 'bg-clay-50/50',
    text: 'text-clay-400',
    accent: 'bg-clay-200',
    dot: 'bg-clay-300',
  },
  'in-progress': {
    bg: 'bg-sage-50/50',
    text: 'text-sage-400',
    accent: 'bg-sage-200',
    dot: 'bg-sage-300',
  },
  'done': {
    bg: 'bg-forest-50/50',
    text: 'text-forest-300',
    accent: 'bg-forest-200',
    dot: 'bg-forest-300',
  },
};

export default function KanbanColumn({ status, tasks, delay = 0 }: KanbanColumnProps) {
  const colors = statusColors[status];
  const { setNodeRef, isOver } = useDroppable({ id: status });

  const taskIds = tasks.map((t) => t.id);

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay, ease: [0.16, 1, 0.3, 1] }}
      className="flex-1 min-w-0"
    >
      <div
        className={`rounded-2xl p-4 h-full transition-all duration-200 ${
          isOver ? 'ring-2 ring-forest-300/30 bg-forest-50/30' : colors.bg
        }`}
      >
        <div className="flex items-center justify-between mb-4 px-1">
          <div className="flex items-center gap-2">
            <span className={`w-2 h-2 rounded-full ${colors.dot}`} />
            <h2 className={`font-semibold text-sm ${colors.text}`}>
              {STATUS_LABELS[status]}
            </h2>
          </div>
          <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${colors.bg} ${colors.text} bg-white/60`}>
            {tasks.length}
          </span>
        </div>

        <div
          ref={setNodeRef}
          className="space-y-3 min-h-[100px]"
        >
          <SortableContext items={taskIds} strategy={verticalListSortingStrategy}>
            {tasks.map((task, index) => (
              <TaskCard key={task.id} task={task} index={index} />
            ))}
          </SortableContext>

          {tasks.length === 0 && (
            <div className="flex flex-col items-center justify-center py-10 text-forest-300/30">
              <div className="w-12 h-12 rounded-2xl bg-white/60 flex items-center justify-center mb-2">
                <span className="text-2xl">✓</span>
              </div>
              <p className="text-xs font-medium">暂无任务</p>
            </div>
          )}
        </div>
      </div>
    </motion.div>
  );
}
