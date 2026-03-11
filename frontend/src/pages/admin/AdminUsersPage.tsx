import { useNavigate } from "react-router-dom";
import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Eye, Pencil, Plus } from "lucide-react";
import { api } from "@/services/api";
import { useToast } from "@/hooks/use-toast";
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
}

const normalizeKey = (value?: string | null) => (value || "").trim().toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "");
const toLabel = (value: string) => value.split("_").map((part) => part.charAt(0).toUpperCase() + part.slice(1)).join(" ");

export default function AdminUsersPage() {
  const { toast } = useToast();
  const navigate = useNavigate();
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [isEditOpen, setIsEditOpen] = useState(false);
  const [editingUserId, setEditingUserId] = useState<number | null>(null);
  const [saving, setSaving] = useState(false);
  const [typeOptions, setTypeOptions] = useState<string[]>([]);
  const [speciesByType, setSpeciesByType] = useState<Record<string, string[]>>({});

  const [createForm, setCreateForm] = useState({
    name: "",
    email: "",
    password: "",
    phone: "",
    location: "",
    farm_name: "",
    acres: "",
    aquaculture_type: "",
    aquaculture_species: "",
    company: "",
  });

  const [editForm, setEditForm] = useState({
    name: "",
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

      if (types.length > 0) {
        const defaultType = types.includes("fish") ? "fish" : types[0];
        const defaultSpecies = speciesMap[defaultType]?.[0] || "";
        setCreateForm((p) => ({
          ...p,
          aquaculture_type: p.aquaculture_type || defaultType,
          aquaculture_species: p.aquaculture_species || defaultSpecies,
        }));
        setEditForm((p) => ({
          ...p,
          aquaculture_type: p.aquaculture_type || defaultType,
          aquaculture_species: p.aquaculture_species || defaultSpecies,
        }));
      }
    } catch (error) {
      console.error("Failed to fetch aquaculture profiles:", error);
    }
  };

  const fetchUsers = async () => {
    try {
      const data = await api.getUsers();
      const onlyUsers = data.filter((u: User) => String(u.role).toLowerCase() === "user");
      setUsers(onlyUsers);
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

  const resolveTypeAndSpecies = (typeValue?: string | null, speciesValue?: string | null) => {
    const normalizedType = normalizeKey(typeValue);
    const normalizedSpecies = normalizeKey(speciesValue);
    const foundType = typeOptions.includes(normalizedType)
      ? normalizedType
      : typeOptions.find((t) => t === `${normalizedType}s` || `${t}s` === normalizedType || t.replace(/s$/, "") === normalizedType)
      || typeOptions[0]
      || "";
    const speciesOptions = speciesByType[foundType] || [];
    const foundSpecies = speciesOptions.includes(normalizedSpecies) ? normalizedSpecies : (speciesOptions[0] || "");
    return { foundType, foundSpecies };
  };

  const openEditDialog = async (userId: number) => {
    try {
      setSaving(true);
      const response = await api.getUser(userId);
      const user = response.data as User;
      setEditingUserId(user.id);
      const { foundType, foundSpecies } = resolveTypeAndSpecies(user.aquaculture_type, user.aquaculture_species);
      setEditForm({
        name: user.name || "",
        phone: user.phone || "",
        location: user.location || "",
        farm_name: user.farm_name || "",
        acres: user.acres != null ? String(user.acres) : "",
        aquaculture_type: foundType,
        aquaculture_species: foundSpecies,
        company: user.company || "",
        status: (user.status || "active").toLowerCase(),
      });
      setIsEditOpen(true);
    } catch (error) {
      console.error("Failed to load user details:", error);
      toast({
        variant: "destructive",
        title: "Load failed",
        description: "Could not load user details.",
      });
    } finally {
      setSaving(false);
    }
  };

  const handleCreateUser = async () => {
    if (!/^\d{10}$/.test(createForm.phone)) {
      toast({
        variant: "destructive",
        title: "Invalid phone number",
        description: "Phone number must be exactly 10 digits.",
      });
      return;
    }

    const acresValue = Number(createForm.acres);
    if (Number.isNaN(acresValue) || acresValue < 0) {
      return;
    }

    try {
      setSaving(true);
      await api.createUser({
        name: createForm.name,
        email: createForm.email,
        password: createForm.password,
        role: "user",
        phone: createForm.phone,
        location: createForm.location,
        farm_name: createForm.farm_name,
        acres: acresValue,
        aquaculture_type: createForm.aquaculture_type,
        aquaculture_species: createForm.aquaculture_species,
        company: createForm.company || null,
      });
      setIsCreateOpen(false);
      setCreateForm({
        name: "",
        email: "",
        password: "",
        phone: "",
        location: "",
        farm_name: "",
        acres: "",
        aquaculture_type: typeOptions.includes("fish") ? "fish" : (typeOptions[0] || ""),
        aquaculture_species: (() => {
          const defaultType = typeOptions.includes("fish") ? "fish" : (typeOptions[0] || "");
          return (speciesByType[defaultType] || [])[0] || "";
        })(),
        company: "",
      });
      await fetchUsers();
      toast({
        title: "User created",
        description: "User has been registered successfully.",
      });
    } catch (error: unknown) {
      console.error("Failed to create user:", error);
      const message = getApiErrorMessage(error) || "Unable to create user";
      toast({
        variant: "destructive",
        title: "Create user failed",
        description: String(message),
      });
    } finally {
      setSaving(false);
    }
  };

  const handleUpdateUser = async () => {
    if (!editingUserId) return;
    const acresValue = editForm.acres === "" ? null : Number(editForm.acres);
    if (acresValue !== null && (Number.isNaN(acresValue) || acresValue < 0)) {
      return;
    }

    try {
      setSaving(true);
      await api.updateUser(editingUserId, {
        name: editForm.name,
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
        title: "User updated",
        description: "User profile updated successfully.",
      });
    } catch (error) {
      console.error("Failed to update user:", error);
      const message = (error as any)?.response?.data?.detail || "Unable to update user";
      toast({
        variant: "destructive",
        title: "Update failed",
        description: String(message),
      });
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <div className="text-center py-12">Loading users...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Users</h1>
          <p className="text-muted-foreground text-sm">Register and manage farm users assigned to you</p>
        </div>

        <Dialog open={isCreateOpen} onOpenChange={setIsCreateOpen}>
          <DialogTrigger asChild>
            <Button className="gradient-ocean text-primary-foreground border-0">
              <Plus className="h-4 w-4 mr-2" />
              Register User
            </Button>
          </DialogTrigger>
          <DialogContent className="max-w-2xl">
            <DialogHeader>
              <DialogTitle>Register New User</DialogTitle>
              <DialogDescription>Fill all required aquaculture details.</DialogDescription>
            </DialogHeader>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <Label>Name *</Label>
                <Input value={createForm.name} onChange={(e) => setCreateForm((p) => ({ ...p, name: e.target.value }))} />
              </div>
              <div className="space-y-1.5">
                <Label>Email *</Label>
                <Input type="email" value={createForm.email} onChange={(e) => setCreateForm((p) => ({ ...p, email: e.target.value }))} />
              </div>
              <div className="space-y-1.5">
                <Label>Password *</Label>
                <Input type="password" value={createForm.password} onChange={(e) => setCreateForm((p) => ({ ...p, password: e.target.value }))} />
              </div>
              <div className="space-y-1.5">
                <Label>Phone *</Label>
                <Input
                  inputMode="numeric"
                  pattern="[0-9]*"
                  maxLength={10}
                  value={createForm.phone}
                  onChange={(e) => setCreateForm((p) => ({ ...p, phone: e.target.value.replace(/\D/g, "").slice(0, 10) }))}
                />
              </div>
              <div className="space-y-1.5">
                <Label>Location *</Label>
                <Input value={createForm.location} onChange={(e) => setCreateForm((p) => ({ ...p, location: e.target.value }))} />
              </div>
              <div className="space-y-1.5">
                <Label>Farm/Pond Name *</Label>
                <Input value={createForm.farm_name} onChange={(e) => setCreateForm((p) => ({ ...p, farm_name: e.target.value }))} />
              </div>
              <div className="space-y-1.5">
                <Label>How Many Acres *</Label>
                <Input type="number" min="0" step="0.01" value={createForm.acres} onChange={(e) => setCreateForm((p) => ({ ...p, acres: e.target.value }))} />
              </div>
              <div className="space-y-1.5">
                <Label>Aquaculture Type *</Label>
                <Select
                  value={createForm.aquaculture_type}
                  onValueChange={(value) =>
                    setCreateForm((p) => ({
                      ...p,
                      aquaculture_type: value,
                      aquaculture_species: speciesByType[value]?.[0] || "",
                    }))
                  }
                >
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {typeOptions.map((type) => (
                      <SelectItem key={type} value={type}>{toLabel(type)}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-1.5">
                <Label>Aquaculture Species *</Label>
                <Select
                  value={createForm.aquaculture_species}
                  onValueChange={(value) => setCreateForm((p) => ({ ...p, aquaculture_species: value }))}
                >
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {(speciesByType[createForm.aquaculture_type] || []).map((species) => (
                      <SelectItem key={species} value={species}>{toLabel(species)}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-1.5 md:col-span-2">
                <Label>Company / Group</Label>
                <Input value={createForm.company} onChange={(e) => setCreateForm((p) => ({ ...p, company: e.target.value }))} />
              </div>
            </div>

            <DialogFooter>
              <Button variant="outline" onClick={() => setIsCreateOpen(false)}>Cancel</Button>
              <Button
                onClick={handleCreateUser}
                disabled={
                  saving ||
                  !createForm.name ||
                  !createForm.email ||
                  !createForm.password ||
                  !createForm.phone ||
                  createForm.phone.length !== 10 ||
                  !createForm.location ||
                  !createForm.farm_name ||
                  createForm.acres === "" ||
                  !createForm.aquaculture_species
                }
              >
                {saving ? "Creating..." : "Register User"}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>

      <div className="rounded-lg border bg-card shadow-card overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow className="bg-muted/50">
              <TableHead>Name</TableHead>
              <TableHead>Email</TableHead>
              <TableHead>Type</TableHead>
              <TableHead>Status</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {users.length === 0 ? (
              <TableRow>
                <TableCell colSpan={5} className="text-center py-12 text-muted-foreground">
                  No users found
                </TableCell>
              </TableRow>
            ) : (
              users.map((user) => (
                <TableRow key={user.id} className="cursor-pointer hover:bg-muted/30" onClick={() => navigate(`/admin/users/${user.id}`)}>
                  <TableCell className="font-medium">{user.name}</TableCell>
                  <TableCell className="text-muted-foreground">{user.email}</TableCell>
                  <TableCell>{user.aquaculture_type ? toLabel(normalizeKey(user.aquaculture_type)) : "-"}</TableCell>
                  <TableCell>
                    <Badge variant="outline" className={user.status === "active" ? "border-success text-success" : "border-muted-foreground text-muted-foreground"}>
                      {user.status.toLowerCase()}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right">
                    <div className="flex gap-1 justify-end" onClick={(e) => e.stopPropagation()}>
                      <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => navigate(`/admin/users/${user.id}`)}>
                        <Eye className="h-4 w-4" />
                      </Button>
                      <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => openEditDialog(user.id)}>
                        <Pencil className="h-4 w-4" />
                      </Button>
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
            <DialogTitle>Edit User</DialogTitle>
            <DialogDescription>Update profile and farm details.</DialogDescription>
          </DialogHeader>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label>Name</Label>
              <Input value={editForm.name} onChange={(e) => setEditForm((p) => ({ ...p, name: e.target.value }))} />
            </div>
            <div className="space-y-1.5">
              <Label>Status</Label>
              <Select value={editForm.status} onValueChange={(value) => setEditForm((p) => ({ ...p, status: value }))}>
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
              <Input value={editForm.phone} onChange={(e) => setEditForm((p) => ({ ...p, phone: e.target.value }))} />
            </div>
            <div className="space-y-1.5">
              <Label>Location</Label>
              <Input value={editForm.location} onChange={(e) => setEditForm((p) => ({ ...p, location: e.target.value }))} />
            </div>
            <div className="space-y-1.5">
              <Label>Farm/Pond Name</Label>
              <Input value={editForm.farm_name} onChange={(e) => setEditForm((p) => ({ ...p, farm_name: e.target.value }))} />
            </div>
            <div className="space-y-1.5">
              <Label>How Many Acres</Label>
              <Input type="number" min="0" step="0.01" value={editForm.acres} onChange={(e) => setEditForm((p) => ({ ...p, acres: e.target.value }))} />
            </div>
            <div className="space-y-1.5">
              <Label>Aquaculture Type</Label>
              <Select
                value={editForm.aquaculture_type}
                onValueChange={(value) =>
                  setEditForm((p) => ({
                    ...p,
                    aquaculture_type: value,
                    aquaculture_species: speciesByType[value]?.[0] || "",
                  }))
                }
              >
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>
                  {typeOptions.map((type) => (
                    <SelectItem key={type} value={type}>{toLabel(type)}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Aquaculture Species</Label>
              <Select
                value={editForm.aquaculture_species}
                onValueChange={(value) => setEditForm((p) => ({ ...p, aquaculture_species: value }))}
              >
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>
                  {(speciesByType[editForm.aquaculture_type] || []).map((species) => (
                    <SelectItem key={species} value={species}>{toLabel(species)}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Company / Group</Label>
              <Input value={editForm.company} onChange={(e) => setEditForm((p) => ({ ...p, company: e.target.value }))} />
            </div>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setIsEditOpen(false)}>Cancel</Button>
            <Button onClick={handleUpdateUser} disabled={saving || !editForm.name}>
              {saving ? "Saving..." : "Save Changes"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
