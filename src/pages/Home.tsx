import Header from '@/components/Header';
import FilterBar from '@/components/FilterBar';
import KanbanBoard from '@/components/KanbanBoard';
import TaskModal from '@/components/TaskModal';

export default function Home() {
  return (
    <div className="min-h-screen">
      <Header />
      <FilterBar />
      <KanbanBoard />
      <TaskModal />
    </div>
  );
}