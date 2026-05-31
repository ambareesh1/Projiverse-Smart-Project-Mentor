import { AdminShell } from "@/components/admin/AdminShell";
import { AdminProjectsTable } from "@/components/admin/AdminProjectsTable";

export default function AdminProjectsPage() {
  return (
    <AdminShell>
      <AdminProjectsTable />
    </AdminShell>
  );
}
