"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Tooltip, TooltipContent, TooltipTrigger, TooltipProvider } from "@/components/ui/tooltip";
import { Share2, Check, Loader2 } from "lucide-react";
import { useCreateShareLink } from "@/hooks/use-shares";
import { toast } from "sonner";

interface ShareButtonProps {
  sessionId: string;
  messageId: string;
}

export function ShareButton({ sessionId, messageId }: ShareButtonProps) {
  const { createShareLink, isPending } = useCreateShareLink(sessionId);
  const [copied, setCopied] = useState(false);

  const handleShare = async () => {
    try {
      const result = await createShareLink(messageId);
      await navigator.clipboard.writeText(result.share_url);
      setCopied(true);
      toast.success("Share link copied! Expires in 10 minutes.");
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // error toast is handled by the hook
    }
  };

  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger
          render={
            <Button
              variant="ghost"
              size="icon"
              className="h-7 w-7 text-muted-foreground hover:text-foreground opacity-0 group-hover:opacity-100 transition-opacity"
              onClick={handleShare}
              disabled={isPending}
            />
          }
        >
          {isPending ? (
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
          ) : copied ? (
            <Check className="h-3.5 w-3.5 text-green-500" />
          ) : (
            <Share2 className="h-3.5 w-3.5" />
          )}
        </TooltipTrigger>
        <TooltipContent side="top">
          <p>Share conversation up to here</p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}
