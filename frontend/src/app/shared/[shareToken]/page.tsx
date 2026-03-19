"use client";

import { use, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { $api } from "@/lib/api/query-client";
import { ChatMessage } from "@/components/chat/chat-message";
import { CodeOutput } from "@/components/execution";
import { ArtifactViewer } from "@/components/artifacts";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Clock, Eye, FileText, AlertTriangle, MessageSquarePlus, Loader2 } from "lucide-react";
import { format, formatDistanceToNow } from "date-fns";
import { toast } from "sonner";
import type { components } from "@/types/api";
import type { Artifact, CodeExecution } from "@/types/artifacts";

type ApiMessage = components["schemas"]["MessageResponse"];

function extractData(messages: ApiMessage[]) {
  const executionsByMessage = new Map<string, CodeExecution[]>();
  const artifactsByMessage = new Map<string, Artifact[]>();

  for (const msg of messages) {
    const exec = msg.code_execution;
    if (!exec) continue;

    const ce: CodeExecution = {
      id: exec.id,
      code: exec.code,
      status: exec.status,
      stdout: exec.stdout ?? "",
      stderr: exec.stderr ?? "",
      error: exec.error_message ?? undefined,
      execution_time_ms: exec.execution_time_ms ?? undefined,
      messageId: msg.id,
    };
    executionsByMessage.set(msg.id, [...(executionsByMessage.get(msg.id) ?? []), ce]);

    for (const art of exec.artifacts ?? []) {
      const a: Artifact = {
        id: art.id,
        type: art.artifact_type,
        title: art.filename,
        contentUrl: art.blob_url,
        filename: art.filename,
        fileSize: art.file_size,
        messageId: msg.id,
        executionId: exec.id,
      };
      artifactsByMessage.set(msg.id, [...(artifactsByMessage.get(msg.id) ?? []), a]);
    }
  }

  return { executionsByMessage, artifactsByMessage };
}

interface SharedPageProps {
  params: Promise<{ shareToken: string }>;
}

export default function SharedPage({ params }: SharedPageProps) {
  const { shareToken } = use(params);
  const router = useRouter();
  const [isForking, setIsForking] = useState(false);

  const { data, isLoading, error } = $api.useQuery("get", "/api/shared/{share_token}", {
    params: { path: { share_token: shareToken } },
  });

  const forkMutation = $api.useMutation("post", "/api/shared/{share_token}/fork");

  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 30_000);
    return () => clearInterval(id);
  }, []);

  const grouped = useMemo(() => (data ? extractData(data.messages) : null), [data]);

  const handleContinue = async () => {
    setIsForking(true);
    try {
      const result = await forkMutation.mutateAsync({
        params: { path: { share_token: shareToken } },
      });
      toast.success("Session created! Redirecting...");
      router.push(`/projects/${result.project_id}/sessions/${result.session_id}`);
    } catch {
      toast.error("Failed to create session. The link may have expired.");
      setIsForking(false);
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <div className="flex flex-col items-center gap-3">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
          <p className="text-muted-foreground">Loading shared session...</p>
        </div>
      </div>
    );
  }

  if (error || !data) {
    const isExpired = (error as { status?: number } | undefined)?.status === 410;
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <Card className="max-w-md p-8 text-center">
          <AlertTriangle className="h-12 w-12 mx-auto mb-4 text-destructive" />
          <h1 className="text-xl font-bold mb-2">{isExpired ? "Link Expired" : "Not Found"}</h1>
          <p className="text-muted-foreground">
            {isExpired
              ? "This share link has expired. Share links are valid for 10 minutes."
              : "This share link does not exist or has been revoked."}
          </p>
        </Card>
      </div>
    );
  }

  const { share, session, messages, files } = data;
  const expiresAt = new Date(share.expires_at);
  const isExpiringSoon = expiresAt.getTime() - now < 3 * 60 * 1000;

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60 sticky top-0 z-10">
        <div className="max-w-4xl mx-auto px-6 py-4">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h1 className="text-xl font-bold">{share.title}</h1>
              {share.description && (
                <p className="text-sm text-muted-foreground mt-1">{share.description}</p>
              )}
              <p className="text-xs text-muted-foreground mt-1">Session: {session.name}</p>
            </div>
            <div className="flex items-center gap-3 shrink-0">
              <Badge variant="outline" className="gap-1">
                <Eye className="h-3 w-3" />
                {share.view_count}
              </Badge>
              <Badge variant={isExpiringSoon ? "destructive" : "secondary"} className="gap-1">
                <Clock className="h-3 w-3" />
                Expires {formatDistanceToNow(expiresAt, { addSuffix: true })}
              </Badge>
              <Button onClick={handleContinue} disabled={isForking} size="sm">
                {isForking ? (
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                ) : (
                  <MessageSquarePlus className="h-4 w-4 mr-2" />
                )}
                Continue chatting
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* Files banner */}
      {files.length > 0 && (
        <div className="border-b">
          <div className="max-w-4xl mx-auto px-6 py-3">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="text-xs font-medium text-muted-foreground">Data files:</span>
              {files.map((file) => (
                <Badge key={file.id} variant="outline" className="gap-1 text-xs">
                  <FileText className="h-3 w-3" />
                  {file.original_filename}
                </Badge>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Messages */}
      <main className="max-w-4xl mx-auto px-6 py-8">
        {messages.map((message) => {
          const execs = grouped?.executionsByMessage.get(message.id) ?? [];
          const arts = grouped?.artifactsByMessage.get(message.id) ?? [];

          return (
            <div key={message.id}>
              <ChatMessage message={message} readOnly />

              {execs.map((execution) => (
                <CodeOutput key={execution.id} execution={execution} />
              ))}

              {arts.map((artifact) => (
                <ArtifactViewer key={artifact.id} artifact={artifact} />
              ))}
            </div>
          );
        })}

        {/* Continue CTA */}
        <div className="mt-10 flex justify-center">
          <Card className="px-8 py-6 text-center max-w-md">
            <MessageSquarePlus className="h-8 w-8 mx-auto mb-3 text-primary" />
            <h3 className="font-semibold mb-1">Want to continue this analysis?</h3>
            <p className="text-sm text-muted-foreground mb-4">
              Fork this session and pick up right where it left off.
            </p>
            <Button onClick={handleContinue} disabled={isForking} className="w-full">
              {isForking ? (
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
              ) : (
                <MessageSquarePlus className="h-4 w-4 mr-2" />
              )}
              Continue chatting
            </Button>
          </Card>
        </div>

        {/* Footer */}
        <div className="mt-12 pt-6 border-t text-center">
          <p className="text-xs text-muted-foreground">
            Shared from AIDO Experiment Sandbox &middot;{" "}
            {format(new Date(share.created_at), "MMM d, yyyy 'at' h:mm a")}
          </p>
        </div>
      </main>
    </div>
  );
}
