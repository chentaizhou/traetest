## 1. 架构设计

```mermaid
graph TD
    A["前端 React 应用"] --> B["状态管理 (React Hooks + Context)"]
    B --> C["本地存储 (localStorage)"]
    A --> D["UI 组件库"]
    D --> E["任务看板组件"]
    D --> F["任务卡片组件"]
    D --> G["表单弹窗组件"]
    D --> H["筛选栏组件"]
    D --> I["统计概览组件"]
```

## 2. 技术描述

- **前端**：React@18 + TypeScript + Tailwind CSS@3 + Vite
- **初始化工具**：Vite
- **后端**：无后端，纯前端应用
- **数据存储**：localStorage 本地持久化
- **拖拽库**：@dnd-kit/core + @dnd-kit/sortable（轻量级拖拽解决方案）
- **图标**：lucide-react（简洁线性图标库）
- **动画**：CSS Transitions + framer-motion（流畅的交互动效）

## 3. 路由定义

| 路由 | 用途 |
|------|------|
| / | 主页面 - 任务看板、筛选、统计、任务管理 |

## 4. 数据模型

### 4.1 数据模型定义

```mermaid
erDiagram
    TASK {
        string id PK
        string title
        string description
        string status
        string priority
        date dueDate
        date createdAt
        date updatedAt
    }
```

### 4.2 TypeScript 类型定义

```typescript
type TaskStatus = 'todo' | 'in-progress' | 'done';
type TaskPriority = 'high' | 'medium' | 'low';

interface Task {
  id: string;
  title: string;
  description: string;
  status: TaskStatus;
  priority: TaskPriority;
  dueDate: string | null;
  createdAt: string;
  updatedAt: string;
}

interface TaskStats {
  total: number;
  todo: number;
  inProgress: number;
  done: number;
  overdue: number;
  today: number;
  completionRate: number;
}

type FilterPriority = 'all' | TaskPriority;
type SortBy = 'createdAt' | 'dueDate' | 'priority';
```

### 4.3 本地存储结构

```typescript
// localStorage key: 'task-manager-data'
interface StorageData {
  tasks: Task[];
  version: string;
}
```

## 5. 组件架构

```mermaid
graph TD
    App["App.tsx"] --> Header["Header 组件"]
    App --> FilterBar["FilterBar 筛选栏"]
    App --> KanbanBoard["KanbanBoard 看板"]
    App --> TaskModal["TaskModal 弹窗"]
    App --> StatsPanel["StatsPanel 统计面板"]
    
    KanbanBoard --> KanbanColumn["KanbanColumn 列"]
    KanbanColumn --> TaskCard["TaskCard 卡片"]
    
    TaskModal --> TaskForm["TaskForm 表单"]
```

## 6. 核心模块说明

### 6.1 状态管理
- 使用 React Context + useReducer 管理全局任务状态
- 自定义 useTasks Hook 封装任务操作逻辑
- 使用 useEffect 监听状态变化并持久化到 localStorage

### 6.2 拖拽功能
- 使用 @dnd-kit 实现任务卡片的拖拽排序和跨列拖拽
- 拖拽过程中实时更新任务状态
- 拖拽结束后自动保存到本地存储

### 6.3 筛选与搜索
- 支持按优先级筛选（全部/高/中/低）
- 支持关键词搜索（匹配标题和描述）
- 支持多种排序方式（创建时间/截止日期/优先级）

### 6.4 统计计算
- 实时计算任务完成率
- 统计今日任务和逾期任务
- 各状态任务数量统计
