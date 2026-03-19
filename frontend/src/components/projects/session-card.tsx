"use client";

import { type MouseEvent } from "react";
import { useRouter } from "next/navigation";
import { Card, CardFooter, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { MoreVertical, Pencil, Trash2, Calendar, MessageSquare } from "lucide-react";
import { formatDistanceToNow } from "date-fns";
import { Session } from "@/types/session";

interface SessionCardProps {
  session: Session;
  projectId: string;
  onEdit: (session: Pick<Session, "id" | "name" | "description">) => void;
  onDelete: (sessionId: string) => void;
}

export function SessionCard({ session, projectId, onEdit, onDelete }: SessionCardProps) {
  const router = useRouter();

  const handleCardClick = () => {
    router.push(`/projects/${projectId}/sessions/${session.id}`);
  };

  const handleEdit = (e: MouseEvent) => {
    e.stopPropagation();
    onEdit(session);
  };

  const handleDelete = (e: MouseEvent) => {
    e.stopPropagation();
    onDelete(session.id);
  };

  return (
    <Card
      className="group relative overflow-hidden hover:shadow-lg transition-all duration-200 cursor-pointer hover:border-primary/50 flex flex-col"
      onClick={handleCardClick}
    >
      {/* Header with icon and menu */}
      <CardHeader className="pb-4 flex-1">
        <div className="flex items-start justify-between gap-3">
          <div
            className="flex items-start gap-3 flex-1 min-w-0"
            style={{ maxWidth: "calc(100% - 40px)" }}
          >
            <div className="flex-1 min-w-0 space-y-2" style={{ width: 0 }}>
              <div className="flex items-center gap-2 min-w-0">
                <h3
                  className="text-lg font-semibold leading-tight flex-1 min-w-0"
                  style={{
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                    whiteSpace: "nowrap",
                    display: "block",
                    width: "100%",
                  }}
                  title={session.name}
                >
                  {session.name}
                </h3>
                {session.message_count > 0 && (
                  <Badge variant="secondary" className="text-xs shrink-0 h-5">
                    {session.message_count}
                  </Badge>
                )}
              </div>
              {session.description && (
                <p
                  className="text-sm text-muted-foreground"
                  style={{
                    display: "-webkit-box",
                    WebkitLineClamp: 2,
                    WebkitBoxOrient: "vertical",
                    overflow: "hidden",
                    wordBreak: "break-word",
                  }}
                  title={session.description}
                >
                  {session.description}
                </p>
              )}
            </div>
          </div>
          <DropdownMenu>
            <DropdownMenuTrigger
              onClick={(e) => e.stopPropagation()}
              className="h-8 w-8 shrink-0 opacity-0 group-hover:opacity-100 transition-opacity inline-flex items-center justify-center rounded-md hover:bg-accent hover:text-accent-foreground"
            >
              <MoreVertical className="h-4 w-4" />
              <span className="sr-only">Open menu</span>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem onClick={handleEdit}>
                <Pencil className="h-4 w-4 mr-2" />
                Edit
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem onClick={handleDelete} className="text-destructive">
                <Trash2 className="h-4 w-4 mr-2" />
                Delete
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </CardHeader>

      {/* Footer with timestamp */}
      <CardFooter className="pt-3 pb-3 border-t mt-auto">
        <div className="flex items-center justify-between w-full text-xs text-muted-foreground">
          <div className="flex items-center">
            <MessageSquare className="h-3.5 w-3.5 mr-1.5" />
            <span>{session.message_count} messages</span>
          </div>
          <div className="flex items-center">
            <Calendar className="h-3.5 w-3.5 mr-1.5" />
            <span suppressHydrationWarning>
              {formatDistanceToNow(new Date(session.updated_at), { addSuffix: true })}
            </span>
          </div>
        </div>
      </CardFooter>
    </Card>
  );
}
