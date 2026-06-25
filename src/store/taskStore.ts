import { create } from 'zustand';
import { Task, TaskStatus, TaskPriority, TaskStats, FilterPriority, SortBy, PRIORITY_ORDER } from '@/types/task';

const STORAGE_KEY = 'task-manager-data';

interface TaskStore {
  tasks: Task[];
  filterPriority: FilterPriority;
  sortBy: SortBy;
  searchQuery: string;
  modalOpen: boolean;
  editingTask: Task | null;

  addTask: (task: Omit<Task, 'id' | 'createdAt' | 'updatedAt'>) => void;
  updateTask: (id: string, updates: Partial<Task>) => void;
  deleteTask: (id: string) => void;
  toggleTaskStatus: (id: string) => void;
  setTaskStatus: (id: string, status: TaskStatus) => void;
  reorderTasks: (activeId: string, overId: string) => void;

  setFilterPriority: (priority: FilterPriority) => void;
  setSortBy: (sortBy: SortBy) => void;
  setSearchQuery: (query: string) => void;

  openModal: (task?: Task) => void;
  closeModal: () => void;

  getFilteredTasks: () => Task[];
  getTasksByStatus: (status: TaskStatus) => Task[];
  getStats: () => TaskStats;
}

function loadFromStorage(): Task[] {
  try {
    const data = localStorage.getItem(STORAGE_KEY);
    if (data) {
      const parsed = JSON.parse(data);
      return parsed.tasks || [];
    }
  } catch (e) {
    console.error('Failed to load tasks from storage:', e);
  }
  return getInitialTasks();
}

function saveToStorage(tasks: Task[]) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ tasks, version: '1.0' }));
  } catch (e) {
    console.error('Failed to save tasks to storage:', e);
  }
}

function generateId(): string {
  return Date.now().toString(36) + Math.random().toString(36).substr(2);
}

function getInitialTasks(): Task[] {
  const now = new Date();
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const tomorrow = new Date(today);
  tomorrow.setDate(tomorrow.getDate() + 1);
  const nextWeek = new Date(today);
  nextWeek.setDate(nextWeek.getDate() + 7);
  const yesterday = new Date(today);
  yesterday.setDate(yesterday.getDate() - 1);

  return [
    {
      id: generateId(),
      title: '完成项目需求文档',
      description: '整理并撰写本周项目的需求规格说明书，包括功能列表和技术方案',
      status: 'in-progress',
      priority: 'high',
      dueDate: tomorrow.toISOString().split('T')[0],
      createdAt: yesterday.toISOString(),
      updatedAt: yesterday.toISOString(),
    },
    {
      id: generateId(),
      title: '回复客户邮件',
      description: '回复关于产品报价的咨询邮件',
      status: 'todo',
      priority: 'high',
      dueDate: today.toISOString().split('T')[0],
      createdAt: yesterday.toISOString(),
      updatedAt: yesterday.toISOString(),
    },
    {
      id: generateId(),
      title: '团队周会准备',
      description: '准备下周团队周会的演示材料和进度报告',
      status: 'todo',
      priority: 'medium',
      dueDate: nextWeek.toISOString().split('T')[0],
      createdAt: yesterday.toISOString(),
      updatedAt: yesterday.toISOString(),
    },
    {
      id: generateId(),
      title: '学习新技术栈',
      description: '花时间研究一下 React 18 的新特性和最佳实践',
      status: 'todo',
      priority: 'low',
      dueDate: null,
      createdAt: yesterday.toISOString(),
      updatedAt: yesterday.toISOString(),
    },
    {
      id: generateId(),
      title: '代码审查',
      description: '审查团队成员提交的 PR，提出改进建议',
      status: 'done',
      priority: 'medium',
      dueDate: yesterday.toISOString().split('T')[0],
      createdAt: yesterday.toISOString(),
      updatedAt: today.toISOString(),
    },
    {
      id: generateId(),
      title: '整理工作笔记',
      description: '将本周的工作笔记整理归档，方便日后查阅',
      status: 'done',
      priority: 'low',
      dueDate: yesterday.toISOString().split('T')[0],
      createdAt: yesterday.toISOString(),
      updatedAt: yesterday.toISOString(),
    },
  ];
}

function isToday(dateStr: string): boolean {
  const date = new Date(dateStr);
  const today = new Date();
  return (
    date.getFullYear() === today.getFullYear() &&
    date.getMonth() === today.getMonth() &&
    date.getDate() === today.getDate()
  );
}

function isOverdue(task: Task): boolean {
  if (!task.dueDate || task.status === 'done') return false;
  const dueDate = new Date(task.dueDate);
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  return dueDate < today;
}

export const useTaskStore = create<TaskStore>((set, get) => ({
  tasks: loadFromStorage(),
  filterPriority: 'all',
  sortBy: 'createdAt',
  searchQuery: '',
  modalOpen: false,
  editingTask: null,

  addTask: (taskData) => {
    const now = new Date().toISOString();
    const newTask: Task = {
      ...taskData,
      id: generateId(),
      createdAt: now,
      updatedAt: now,
    };
    set((state) => {
      const tasks = [...state.tasks, newTask];
      saveToStorage(tasks);
      return { tasks };
    });
  },

  updateTask: (id, updates) => {
    set((state) => {
      const tasks = state.tasks.map((task) =>
        task.id === id
          ? { ...task, ...updates, updatedAt: new Date().toISOString() }
          : task
      );
      saveToStorage(tasks);
      return { tasks };
    });
  },

  deleteTask: (id) => {
    set((state) => {
      const tasks = state.tasks.filter((task) => task.id !== id);
      saveToStorage(tasks);
      return { tasks };
    });
  },

  toggleTaskStatus: (id) => {
    set((state) => {
      const tasks = state.tasks.map((task) => {
        if (task.id !== id) return task;
        let newStatus: TaskStatus;
        if (task.status === 'todo') newStatus = 'in-progress';
        else if (task.status === 'in-progress') newStatus = 'done';
        else newStatus = 'todo';
        return { ...task, status: newStatus, updatedAt: new Date().toISOString() };
      });
      saveToStorage(tasks);
      return { tasks };
    });
  },

  setTaskStatus: (id, status) => {
    set((state) => {
      const tasks = state.tasks.map((task) =>
        task.id === id
          ? { ...task, status, updatedAt: new Date().toISOString() }
          : task
      );
      saveToStorage(tasks);
      return { tasks };
    });
  },

  reorderTasks: (activeId, overId) => {
    set((state) => {
      const tasks = [...state.tasks];
      const activeIndex = tasks.findIndex((t) => t.id === activeId);
      const overIndex = tasks.findIndex((t) => t.id === overId);
      if (activeIndex === -1 || overIndex === -1) return state;

      const [movedTask] = tasks.splice(activeIndex, 1);
      const overTaskStatus = tasks[overIndex]?.status;
      if (overTaskStatus && movedTask.status !== overTaskStatus) {
        movedTask.status = overTaskStatus;
        movedTask.updatedAt = new Date().toISOString();
      }
      tasks.splice(overIndex, 0, movedTask);
      saveToStorage(tasks);
      return { tasks };
    });
  },

  setFilterPriority: (priority) => set({ filterPriority: priority }),
  setSortBy: (sortBy) => set({ sortBy }),
  setSearchQuery: (query) => set({ searchQuery: query }),

  openModal: (task) => set({ modalOpen: true, editingTask: task || null }),
  closeModal: () => set({ modalOpen: false, editingTask: null }),

  getFilteredTasks: () => {
    const { tasks, filterPriority, sortBy, searchQuery } = get();
    let filtered = [...tasks];

    if (filterPriority !== 'all') {
      filtered = filtered.filter((t) => t.priority === filterPriority);
    }

    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase();
      filtered = filtered.filter(
        (t) =>
          t.title.toLowerCase().includes(query) ||
          t.description.toLowerCase().includes(query)
      );
    }

    filtered.sort((a, b) => {
      if (sortBy === 'priority') {
        return PRIORITY_ORDER[b.priority] - PRIORITY_ORDER[a.priority];
      }
      if (sortBy === 'dueDate') {
        if (!a.dueDate && !b.dueDate) return 0;
        if (!a.dueDate) return 1;
        if (!b.dueDate) return -1;
        return new Date(a.dueDate).getTime() - new Date(b.dueDate).getTime();
      }
      return new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime();
    });

    return filtered;
  },

  getTasksByStatus: (status) => {
    const filtered = get().getFilteredTasks();
    return filtered.filter((t) => t.status === status);
  },

  getStats: () => {
    const { tasks } = get();
    const total = tasks.length;
    const todo = tasks.filter((t) => t.status === 'todo').length;
    const inProgress = tasks.filter((t) => t.status === 'in-progress').length;
    const done = tasks.filter((t) => t.status === 'done').length;
    const overdue = tasks.filter(isOverdue).length;
    const today = tasks.filter((t) => t.dueDate && isToday(t.dueDate)).length;
    const completionRate = total > 0 ? Math.round((done / total) * 100) : 0;

    return { total, todo, inProgress, done, overdue, today, completionRate };
  },
}));
