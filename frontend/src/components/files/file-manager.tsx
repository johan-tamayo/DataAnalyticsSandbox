"use client";

import { useState } from "react";
import { FileUpload } from "./file-upload";
import { FileList } from "./file-list";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { useSessionFiles } from "@/hooks/use-files";

interface FileManagerProps {
  sessionId: string;
  onFilePreview?: (fileId: string) => void;
  className?: string;
}

export function FileManager({ sessionId, onFilePreview, className }: FileManagerProps) {
  const { data: files } = useSessionFiles(sessionId);
  const [activeTab, setActiveTab] = useState<string>("upload");

  const handleUploadComplete = () => {
    setActiveTab("files");
  };

  const fileCount = files?.length || 0;

  return (
    <Card className={className}>
      <CardHeader>
        <CardTitle>File Management</CardTitle>
        <CardDescription>Upload and manage data files for analysis</CardDescription>
      </CardHeader>
      <CardContent>
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="upload">Upload</TabsTrigger>
            <TabsTrigger value="files">
              Files
              {fileCount > 0 && (
                <Badge variant="secondary" className="ml-2">
                  {fileCount}
                </Badge>
              )}
            </TabsTrigger>
          </TabsList>
          <TabsContent value="upload" className="space-y-4">
            <FileUpload sessionId={sessionId} onUploadComplete={handleUploadComplete} />
          </TabsContent>
          <TabsContent value="files">
            <ScrollArea className="h-[400px] pr-4">
              <FileList sessionId={sessionId} onFilePreview={onFilePreview} />
            </ScrollArea>
          </TabsContent>
        </Tabs>
      </CardContent>
    </Card>
  );
}
