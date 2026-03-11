import { useNavigate } from "react-router-dom";
import { useEffect, useMemo, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { StatCard } from "@/components/StatCard";
import { api } from "@/services/api";
import { useToast } from "@/hooks/use-toast";
import { KeyRound, Pencil, ShieldCheck, Trash2, Users } from "lucide-react";
import { getApiErrorMessage } from "@/lib/getApiErrorMessage";

interface User {
  id: number;
  name: string;
  email: string;
  role: "admin" | "manager" | "user";
  status: "active" | "inactive" | "suspended";
  phone?: string;
  company?: string;
  location?: string;
  farm_name?: string;
  acres?: number;
  aquaculture_type?: string;
  aquaculture_species?: string;
  devices_count?: number;
}

const normalizeKey = (value?: string | null) => (value || "").trim().toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "");
const toLabel = (value: string) => value.split("_").map((part) => part.charAt(0).toUpperCase() + part.slice(1)).join(" ");
const statusStyles: Record<string, string> = {
  active: "border-success text-success",
  inactive: "border-muted-foreground text-muted-foreground",
  suspended: "border-destructive text-destructive",
};

export default function ManagerUsersPage() {
  const { toast } = useToast();
  const navigate = useNavigate();
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState("");
  const [isEditOpen, setIsEditOpen] = useState(false);
  const [isResetPasswordOpen, setIsResetPasswordOpen] = useState(false);
  const [editingUserId, setEditingUserId] = useState<number | null>(null);
  const [resetTarget, setResetTarget] = useState<User | null>(null);
  const [saving, setSaving] = useState(false);
  const [typeOptions, setTypeOptions] = useState<string[]>([]);
  const [speciesByType, setSpeciesByType] = useState<Record<string, string[]>>({});
  const [resetPassword, setResetPassword] = useState("");
  const [editForm, setEditForm] = useState({
    name: "",
    email: "",
    phone: "",
    location: "",
    farm_name: "",
    acres: "",
    aquaculture_type: "",
    aquaculture_species: "",
    company: "",
    status: "active",
  });

  const fetchAquacultureOptions = async () => {
    try {
      const response = await api.getAquacultureProfiles();
      const profiles = (response.data || {}) as Record<string, Record<string, unknown>>;
      const types = Object.keys(profiles);
      const speciesMap: Record<string, string[]> = {};

      for (const type of types) {
        speciesMap[type] = Object.keys(profiles[type] || {});
      }

      setTypeOptions(types);
      setSpeciesByType(speciesMap);
    } catch (error) {
      console.error("Failed to fetch aquaculture profiles:", error);
    }
  };

  const fetchUsers = async () => {
    try {
      const data = await api.getUsers();
      setUsers((data as User[]).filter((user) => String(user.role).toLowerCase() !== "manager"));
    } catch (error) {
      console.error("Failed to fetch users:", error);
      toast({
        variant: "destructive",
        title: "Load failed",
        description: "Could not fetch users.",
      });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAquacultureOptions();
    fetchUsers();
  }, []);

  const filteredUsers = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    if (!normalized) return users;
    return users.filter((user) =>
      user.name.toLowerCase().includes(normalized) ||
      user.email.toLowerCase().includes(normalized) ||
      String(user.role).toLowerCase().includes(normalized) ||
      String(user.status).toLowerCase().includes(normalized)
    );
  }, [users, query]);

  const userSummary = useMemo(
    () => ({
      admins: users.filter((user) => String(user.role).toLowerCase() === "admin").length,
      standardUsers: users.filter((user) => String(user.role).toLowerCase() === "user").length,
      active: users.filter((user) => String(user.status).toLowerCase() === "active").length,
      suspended: users.filter((user) => String(user.status).toLowerCase() === "suspended").length,
    }),
    [users]
  );

  const resolveType = (typeValue?: string | null) => {
    const normalizedType = normalizeKey(typeValue);
    return (
      typeOptions.includes(normalizedType)
        ? normalizedType
        : typeOptions.find((type) => type === `${normalizedType}s` || `${type}s` === normalizedType || type.replace(/s$/, "") === normalizedType)
        || typeOptions[0]
        || ""
    );
  };

  const openEditDialog = async (userId: number) => {
    try {
      setSaving(true);
      const response = await api.getUser(userId);
      const user = response.data as User;
      if (String(user.role).toLowerCase() !== "admin") {
        toast({
          variant: "destructive",
          title: "Not allowed",
          description: "Managers can only edit admin accounts.",
        });
        return;
      }
      setEditingUserId(user.id);
      setEditForm({
        name: user.name || "",
        email: user.email || "",
        phone: user.phone || "",
        location: user.location || "",
        farm_name: user.farm_name || "",
        acres: user.acres != null ? String(user.acres) : "",
        aquaculture_type: resolveType(user.aquaculture_type),
        aquaculture_species: user.aquaculture_species || "",
        company: user.company || "",
        status: (user.status || "active").toLowerCase(),
      });
      setIsEditOpen(true);
    } catch (error) {
      toast({
        variant: "destructive",
        title: "Load failed",
        description: "Could not load user details.",
      });
    } finally {
      setSaving(false);
    }
  };

  const handleUpdateUser = async () => {
    if (!editingUserId) return;
    if (!editForm.email) {
      toast({
        variant: "destructive",
        title: "Invalid email",
        description: "Email is required.",
      });
      return;
    }
    if (editForm.phone && !/^\d{10}$/.test(editForm.phone)) {
      toast({
        variant: "destructive",
        title: "Invalid phone number",
        description: "Phone number must be exactly 10 digits.",
      });
      return;
    }
    const acresValue = editForm.acres === "" ? null : Number(editForm.acres);
    if (acresValue !== null && (Number.isNaN(acresValue) || acresValue < 0)) {
      toast({
        variant: "destructive",
        title: "Invalid acres",
        description: "Acres must be non-negative.",
      });
      return;
    }

    try {
      setSaving(true);
      await api.updateUser(editingUserId, {
        name: editForm.name,
        email: editForm.email,
        phone: editForm.phone || null,
        location: editForm.location || null,
        farm_name: editForm.farm_name || null,
        acres: acresValue,
        aquaculture_type: editForm.aquaculture_type || null,
        aquaculture_species: editForm.aquaculture_species || null,
        company: editForm.company || null,
      });

      if (editForm.status === "active") await api.activateUser(editingUserId);
      if (editForm.status === "inactive") await api.deactivateUser(editingUserId);
      if (editForm.status === "suspended") await api.suspendUser(editingUserId);

      setIsEditOpen(false);
      setEditingUserId(null);
      await fetchUsers();
      toast({
        title: "Updated",
        description: "User updated successfully.",
      });
    } catch (error: unknown) {
      const message = getApiErrorMessage(error) || "Unable to update user";
      toast({
        variant: "destructive",
        title: "Update failed",
        description: String(message),
      });
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteUser = async (user: User) => {
    if (String(user.role).toLowerCase() !== "admin") {
      toast({
        variant: "destructive",
        title: "Not allowed",
        description: "Managers can only delete admin accounts.",
      });
      return;
    }
    try {
      await api.deleteUser(user.id);
      toast({
        title: "Deleted",
        description: `${String(user.role).toLowerCase() === "admin" ? "Admin" : "User"} deleted successfully.`,
      });
      await fetchUsers();
    } catch (error: unknown) {
      const message = getApiErrorMessage(error) || "Unable to delete user";
      toast({
        variant: "destructive",
        title: "Delete failed",
        description: String(message),
      });
    }
  };

  const openResetPasswordDialog = (user: User) => {
    if (String(user.role).toLowerCase() !== "admin") {
      toast({
        variant: "destructive",
        title: "Not allowed",
        description: "Managers can only reset passwords for admin accounts.",
      });
      return;
    }
    setResetTarget(user);
    setResetPassword("");
    setIsResetPasswordOpen(true);
  };

  const handleResetPassword = async () => {
    if (!resetTarget || !resetPassword) return;
    try {
      setSaving(true);
      await api.resetUserPassword(resetTarget.id, resetPassword);
      setIsResetPasswordOpen(false);
      setResetTarget(null);
      setResetPassword("");
      toast({
        title: "Password reset",
        description: `Password updated for ${resetTarget.email}.`,
      });
    } catch (error: unknown) {
      const message = getApiErrorMessage(error) || "Unable to reset password";
      toast({
        variant: "destructive",
        title: "Reset failed",
        description: String(message),
      });
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <div className="py-12 text-center">Loading users...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Users</h1>
          <p className="text-sm text-muted-foreground">Edit profiles, change status, remove accounts, and handle password reset requests.</p>
        </div>
        <Input
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Search by name, email, role, or status"
          className="sm:max-w-sm"
        />
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard title="Admins" value={userSummary.admins} icon={ShieldCheck} variant="default" />
        <StatCard title="Users" value={userSummary.standardUsers} icon={Users} variant="primary" />
        <StatCard title="Active Accounts" value={userSummary.active} icon={Users} variant="accent" />
        <StatCard title="Suspended" value={userSummary.suspended} icon={KeyRound} variant={userSummary.suspended > 0 ? "destructive" : "default"} />
      </div>

      <div className="overflow-hidden rounded-lg border bg-card shadow-card">
        <Table>
          <TableHeader>
            <TableRow className="bg-muted/50">
              <TableHead>Name</TableHead>
              <TableHead>Email</TableHead>
              <TableHead>Role</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Devices</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {filteredUsers.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} className="py-12 text-center text-muted-foreground">
                  No users found
                </TableCell>
              </TableRow>
            ) : (
              filteredUsers.map((user) => (
                <TableRow key={user.id} className="cursor-pointer hover:bg-muted/30" onClick={() => navigate(`/manager/users/${user.id}`)}>
                  <TableCell className="font-medium">{user.name}</TableCell>
                  <TableCell className="text-muted-foreground">{user.email}</TableCell>
                  <TableCell>
                    <Badge variant={user.role === "admin" ? "default" : "secondary"}>{String(user.role).toLowerCase()}</Badge>
                  </TableCell>
                  <TableCell>
                    <Badge variant="outline" className={statusStyles[String(user.status).toLowerCase()]}>
                      {String(user.status).toLowerCase()}
                    </Badge>
                  </TableCell>
                  <TableCell>{user.devices_count ?? 0}</TableCell>
                  <TableCell className="text-right" onClick={(event) => event.stopPropagation()}>
                    <div className="flex justify-end gap-1">
                      {String(user.role).toLowerCase() === "admin" ? (
                        <>
                          <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => openEditDialog(user.id)} aria-label="Edit admin">
                            <Pencil className="h-4 w-4" />
                          </Button>
                          <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => openResetPasswordDialog(user)} aria-label="Reset admin password">
                            <KeyRound className="h-4 w-4" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8 text-destructive hover:text-destructive"
                            onClick={() => handleDeleteUser(user)}
                            aria-label="Delete admin"
                          >
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        </>
                      ) : (
                        <span className="text-xs text-muted-foreground">View only</span>
                      )}
                    </div>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      <Dialog open={isEditOpen} onOpenChange={setIsEditOpen}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>Edit Admin</DialogTitle>
            <DialogDescription>Managers can edit admin account details and status.</DialogDescription>
          </DialogHeader>

          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
            <div className="space-y-1.5">
              <Label>Name</Label>
              <Input value={editForm.name} onChange={(event) => setEditForm((previous) => ({ ...previous, name: event.target.value }))} />
            </div>
            <div className="space-y-1.5">
              <Label>Email</Label>
              <Input type="email" value={editForm.email} onChange={(event) => setEditForm((previous) => ({ ...previous, email: event.target.value }))} />
            </div>
            <div className="space-y-1.5">
              <Label>Status</Label>
              <Select value={editForm.status} onValueChange={(value) => setEditForm((previous) => ({ ...previous, status: value }))}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="active">Active</SelectItem>
                  <SelectItem value="inactive">Inactive</SelectItem>
                  <SelectItem value="suspended">Suspended</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Phone</Label>
              <Input
                inputMode="numeric"
                pattern="[0-9]*"
                maxLength={10}
                value={editForm.phone}
                onChange={(event) => setEditForm((previous) => ({ ...previous, phone: event.target.value.replace(/\D/g, "").slice(0, 10) }))}
              />
            </div>
            <div className="space-y-1.5">
              <Label>Location</Label>
              <Input value={editForm.location} onChange={(event) => setEditForm((previous) => ({ ...previous, location: event.target.value }))} />
            </div>
            <div className="space-y-1.5">
              <Label>Farm/Pond Name</Label>
              <Input value={editForm.farm_name} onChange={(event) => setEditForm((previous) => ({ ...previous, farm_name: event.target.value }))} />
            </div>
            <div className="space-y-1.5">
              <Label>How Many Acres</Label>
              <Input type="number" min="0" step="0.01" value={editForm.acres} onChange={(event) => setEditForm((previous) => ({ ...previous, acres: event.target.value }))} />
            </div>
            <div className="space-y-1.5">
              <Label>Aquaculture Type</Label>
              <Select value={editForm.aquaculture_type} onValueChange={(value) => setEditForm((previous) => ({ ...previous, aquaculture_type: value, aquaculture_species: "" }))}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>
                  {typeOptions.map((type) => (
                    <SelectItem key={type} value={type}>{toLabel(type)}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Species</Label>
              <Select value={editForm.aquaculture_species} onValueChange={(value) => setEditForm((previous) => ({ ...previous, aquaculture_species: value }))}>
                <SelectTrigger><SelectValue placeholder="Select species" /></SelectTrigger>
                <SelectContent>
                  {(speciesByType[editForm.aquaculture_type] || []).map((species) => (
                    <SelectItem key={species} value={species}>{toLabel(species)}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5 md:col-span-2">
              <Label>Company / Group</Label>
              <Input value={editForm.company} onChange={(event) => setEditForm((previous) => ({ ...previous, company: event.target.value }))} />
            </div>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setIsEditOpen(false)}>Cancel</Button>
            <Button onClick={handleUpdateUser} disabled={saving || !editForm.name || !editForm.email}>
              {saving ? "Saving..." : "Save Changes"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={isResetPasswordOpen} onOpenChange={setIsResetPasswordOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Reset Password</DialogTitle>
            <DialogDescription>Set a new password for {resetTarget?.email}. This is intended for forgot-password support.</DialogDescription>
          </DialogHeader>
          <div className="space-y-2">
            <Label>New Password</Label>
            <Input type="password" value={resetPassword} onChange={(event) => setResetPassword(event.target.value)} placeholder="Enter a temporary or final password" />
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setIsResetPasswordOpen(false)}>Cancel</Button>
            <Button onClick={handleResetPassword} disabled={saving || !resetPassword}>
              {saving ? "Updating..." : "Reset Password"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
