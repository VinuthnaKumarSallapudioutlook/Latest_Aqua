import { useAuth } from "@/contexts/AuthContext";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { UserCircle } from "lucide-react";

export default function UserProfilePage() {
  const { user } = useAuth();

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Profile</h1>
        <p className="text-muted-foreground text-sm">Manage your account</p>
      </div>

      <div className="rounded-lg border bg-card shadow-card p-6">
        <div className="flex items-center gap-4 mb-6">
          <div className="p-4 rounded-full bg-primary/10">
            <UserCircle className="h-12 w-12 text-primary" />
          </div>
          <div>
            <h2 className="text-lg font-semibold text-foreground">{user?.name}</h2>
            <p className="text-muted-foreground text-sm">{user?.email}</p>
          </div>
        </div>

        <div className="space-y-4">
          <div className="space-y-2">
            <Label>Full Name</Label>
            <Input defaultValue={user?.name} />
          </div>
          <div className="space-y-2">
            <Label>Email</Label>
            <Input defaultValue={user?.email} type="email" />
          </div>
          <div className="space-y-2">
            <Label>Role</Label>
            <Input value={user?.role} disabled className="bg-muted" />
          </div>
        </div>

        <Button className="mt-6 gradient-ocean text-primary-foreground border-0">Update Profile</Button>
      </div>
    </div>
  );
}
