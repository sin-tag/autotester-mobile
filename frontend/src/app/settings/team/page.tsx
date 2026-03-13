"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, type Team } from "@/lib/api";
import { useAuthStore } from "@/lib/auth";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Copy, Plus, Trash2, Users } from "lucide-react";

export default function TeamPage() {
  const { user } = useAuthStore();
  const queryClient = useQueryClient();
  const [creating, setCreating] = useState(false);
  const [joining, setJoining] = useState(false);
  const [teamName, setTeamName] = useState("");
  const [teamDesc, setTeamDesc] = useState("");
  const [inviteCode, setInviteCode] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const { data: teams } = useQuery<Team[]>({
    queryKey: ["teams"],
    queryFn: api.teams.list,
  });

  const refresh = () => queryClient.invalidateQueries({ queryKey: ["teams"] });

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await api.teams.create({ name: teamName, description: teamDesc });
      setTeamName("");
      setTeamDesc("");
      setCreating(false);
      refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create team");
    }
  };

  const handleJoin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await api.teams.join(inviteCode);
      setInviteCode("");
      setJoining(false);
      refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to join team");
    }
  };

  const handleGenerateInvite = async (teamId: string) => {
    try {
      const { invite_code } = await api.teams.generateInvite(teamId);
      setMessage(`Invite code: ${invite_code}`);
      await navigator.clipboard.writeText(invite_code);
      refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate invite");
    }
  };

  const handleRemoveMember = async (teamId: string, userId: string) => {
    try {
      await api.teams.removeMember(teamId, userId);
      refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to remove member");
    }
  };

  const handleDeleteTeam = async (teamId: string) => {
    try {
      await api.teams.delete(teamId);
      refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete team");
    }
  };

  return (
    <div className="space-y-6 max-w-2xl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Teams</h1>
          <p className="text-muted-foreground">Manage your teams and members</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => setJoining(!joining)}>
            Join Team
          </Button>
          <Button onClick={() => setCreating(!creating)}>
            <Plus className="mr-2 h-4 w-4" />
            Create Team
          </Button>
        </div>
      </div>

      {message && (
        <div className="rounded-md bg-green-500/10 p-3 text-sm text-green-500">{message}</div>
      )}
      {error && (
        <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">{error}</div>
      )}

      {/* Create form */}
      {creating && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Create Team</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleCreate} className="space-y-4">
              <div className="space-y-2">
                <label className="text-sm font-medium">Team Name</label>
                <input
                  type="text"
                  required
                  value={teamName}
                  onChange={(e) => setTeamName(e.target.value)}
                  className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  placeholder="My Team"
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Description</label>
                <input
                  type="text"
                  value={teamDesc}
                  onChange={(e) => setTeamDesc(e.target.value)}
                  className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  placeholder="Optional description"
                />
              </div>
              <div className="flex gap-2">
                <Button type="submit">Create</Button>
                <Button variant="outline" onClick={() => setCreating(false)}>Cancel</Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      {/* Join form */}
      {joining && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Join Team</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleJoin} className="space-y-4">
              <div className="space-y-2">
                <label className="text-sm font-medium">Invite Code</label>
                <input
                  type="text"
                  required
                  value={inviteCode}
                  onChange={(e) => setInviteCode(e.target.value)}
                  className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  placeholder="Paste invite code"
                />
              </div>
              <div className="flex gap-2">
                <Button type="submit">Join</Button>
                <Button variant="outline" onClick={() => setJoining(false)}>Cancel</Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      {/* Team list */}
      {teams && teams.length > 0 ? (
        <div className="space-y-4">
          {teams.map((team) => {
            const isOwner = team.owner_id === user?.id;
            const currentMember = team.members.find((m) => m.user_id === user?.id);
            const isAdmin = currentMember?.role === "admin" || isOwner;

            return (
              <Card key={team.id}>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <div>
                      <CardTitle className="text-base">{team.name}</CardTitle>
                      {team.description && (
                        <CardDescription>{team.description}</CardDescription>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      {isAdmin && (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => handleGenerateInvite(team.id)}
                        >
                          <Copy className="mr-1 h-3 w-3" />
                          Invite
                        </Button>
                      )}
                      {isOwner && (
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-8 w-8 text-destructive"
                          onClick={() => handleDeleteTeam(team.id)}
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      )}
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="space-y-2">
                    <div className="flex items-center gap-2 text-sm text-muted-foreground">
                      <Users className="h-4 w-4" />
                      <span>{team.members.length} members</span>
                      {team.invite_code && isAdmin && (
                        <Badge variant="outline" className="text-xs">
                          Code: {team.invite_code}
                        </Badge>
                      )}
                    </div>
                    <div className="space-y-1">
                      {team.members.map((member) => (
                        <div
                          key={member.user_id}
                          className="flex items-center justify-between rounded-md bg-muted/50 px-3 py-2 text-sm"
                        >
                          <div className="flex items-center gap-2">
                            <span>{member.username || member.email || member.user_id}</span>
                            <Badge variant="secondary" className="text-xs">
                              {member.role}
                            </Badge>
                          </div>
                          {isAdmin && member.user_id !== user?.id && member.role !== "owner" && (
                            <button
                              className="text-muted-foreground hover:text-destructive"
                              onClick={() => handleRemoveMember(team.id, member.user_id)}
                            >
                              <Trash2 className="h-3 w-3" />
                            </button>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      ) : (
        <Card>
          <CardHeader className="flex flex-col items-center py-12">
            <Users className="h-12 w-12 text-muted-foreground/50" />
            <CardTitle className="mt-4">No teams</CardTitle>
            <CardDescription>
              Create a team or join one with an invite code.
            </CardDescription>
          </CardHeader>
        </Card>
      )}
    </div>
  );
}
