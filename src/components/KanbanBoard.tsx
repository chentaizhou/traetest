import { useTaskStore } from '@/store/taskStore';
import { TaskStatus } from '@/types/task';
import KanbanColumn from './KanbanColumn';
import {
  DndContext,
  closestCenter,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors,
  DragEndEvent,
  DragOverlay,
  DragStartEvent,
} from '@dnd-kit/core';
import { sortableKeyboardCoordinates } from '@dnd-kit/sortable';
import { useState } from 'react';
import { Task } from '@/types/task';
import TaskCard from './TaskCard';

const statuses: TaskStatus[] = ['todo', 'in-progress', 'done'];

export default function KanbanBoard() {
  const { getTasksByStatus, tasks, reorderTasks, setTaskStatus } = useTaskStore();
  const [activeTask, setActiveTask] = useState<Task | null>(null);

  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: {
        distance: 5,
      },
    }),
    useSensor(KeyboardSensor, {
      coordinateGetter: sortableKeyboardCoordinates,
    })
  );

  const handleDragStart = (event: DragStartEvent) => {
    const task = tasks.find((t) => t.id === event.active.id);
    if (task) setActiveTask(task);
  };

  const handleDragEnd = (event: DragEndEvent) => {
    setActiveTask(null);
    const { active, over } = event;

    if (!over) return;

    const activeId = active.id as string;
    const overId = over.id as string;

    if (activeId === overId) return;

    if (statuses.includes(overId as TaskStatus)) {
      setTaskStatus(activeId, overId as TaskStatus);
    } else {
      reorderTasks(activeId, overId);
    }
  };

  return (
    <div className="px-6 md:px-10 pb-10">
      <DndContext
        sensors={sensors}
        collisionDetection={closestCenter}
        onDragStart={handleDragStart}
        onDragEnd={handleDragEnd}
      >
        <div className="flex flex-col lg:flex-row gap-4">
          {statuses.map((status, index) => (
            <KanbanColumn
              key={status}
              status={status}
              tasks={getTasksByStatus(status)}
              delay={0.1 + index * 0.1}
            />
          ))}
        </div>

        <DragOverlay>
          {activeTask ? (
            <div className="w-80 rotate-2">
              <TaskCard task={activeTask} index={0} />
            </div>
          ) : null}
        </DragOverlay>
      </DndContext>
    </div>
  );
}
