"use client";

import * as React from "react";
import { cn } from "@/lib/utils";
import { Sidebar } from "./sidebar";
import { Header } from "./header";
import { Breadcrumb, type BreadcrumbItem } from "./breadcrumb";
import { Button } from "@/components/ui/button";
import { Menu, X } from "lucide-react";

interface AppLayoutProps {
  children: React.ReactNode;
  headerTitle?: string;
  headerDescription?: string;
  headerActions?: React.ReactNode;
  breadcrumbItems?: BreadcrumbItem[];
  showSidebar?: boolean;
  rightPanel?: React.ReactNode;
  rightPanelWidth?: "sm" | "md" | "lg";
}

export function AppLayout({
  children,
  headerTitle,
  headerDescription,
  headerActions,
  breadcrumbItems,
  showSidebar = true,
  rightPanel,
  rightPanelWidth = "md",
}: AppLayoutProps) {
  const [sidebarCollapsed, setSidebarCollapsed] = React.useState(false);
  const [mobileSidebarOpen, setMobileSidebarOpen] = React.useState(false);
  const [rightPanelOpen, setRightPanelOpen] = React.useState(true);

  const rightPanelWidthClass = {
    sm: "w-64",
    md: "w-80",
    lg: "w-96",
  }[rightPanelWidth];

  return (
    <div className="flex h-screen overflow-hidden bg-background">
      {/* Mobile Sidebar Overlay */}
      {mobileSidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={() => setMobileSidebarOpen(false)}
        />
      )}

      {/* Sidebar - Desktop */}
      {showSidebar && (
        <>
          <div className="hidden lg:block">
            <Sidebar onCollapse={setSidebarCollapsed} />
          </div>

          {/* Sidebar - Mobile */}
          <div
            className={cn(
              "fixed inset-y-0 left-0 z-50 lg:hidden transition-transform duration-300",
              mobileSidebarOpen ? "translate-x-0" : "-translate-x-full"
            )}
          >
            <Sidebar onCollapse={setSidebarCollapsed} />
          </div>
        </>
      )}

      {/* Main Content Area */}
      <div className="flex flex-1 flex-col overflow-hidden">
        {/* Header */}
        {(headerTitle || headerDescription || headerActions) && (
          <Header
            title={headerTitle}
            description={headerDescription}
            actions={headerActions}
            mobileSidebarToggle={
              showSidebar ? (
                <Button
                  variant="ghost"
                  size="icon"
                  className="lg:hidden shrink-0"
                  onClick={() => setMobileSidebarOpen(!mobileSidebarOpen)}
                >
                  {mobileSidebarOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
                </Button>
              ) : undefined
            }
          />
        )}

        {/* Breadcrumb */}
        {breadcrumbItems && breadcrumbItems.length > 0 && (
          <div className="border-b px-6 py-3">
            <Breadcrumb items={breadcrumbItems} />
          </div>
        )}

        {/* Content with Right Panel */}
        <div className="flex flex-1 overflow-hidden">
          {/* Main Content */}
          <main className="flex-1 overflow-y-auto">{children}</main>

          {/* Right Panel */}
          {rightPanel && (
            <>
              {/* Desktop Right Panel */}
              <div
                className={cn(
                  "hidden lg:flex flex-col border-l bg-background transition-all duration-300",
                  rightPanelOpen ? rightPanelWidthClass : "w-0 border-l-0"
                )}
              >
                {rightPanelOpen && <div className="flex-1 overflow-y-auto">{rightPanel}</div>}
              </div>

              {/* Mobile Right Panel (Modal) */}
              <div className="lg:hidden">
                {rightPanelOpen && (
                  <div className="fixed inset-0 z-50 bg-black/50">
                    <div className="fixed right-0 top-0 bottom-0 w-full max-w-md bg-background shadow-lg">
                      <div className="flex h-16 items-center justify-between border-b px-4">
                        <h2 className="font-semibold">Panel</h2>
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => setRightPanelOpen(false)}
                        >
                          <X className="h-5 w-5" />
                        </Button>
                      </div>
                      <div className="overflow-y-auto h-[calc(100vh-4rem)]">{rightPanel}</div>
                    </div>
                  </div>
                )}
              </div>
            </>
          )}
        </div>
      </div>

      {/* Right Panel Toggle (when collapsed) */}
      {rightPanel && !rightPanelOpen && (
        <Button
          variant="outline"
          size="icon"
          className="fixed right-4 bottom-4 h-12 w-12 rounded-full shadow-lg"
          onClick={() => setRightPanelOpen(true)}
        >
          <Menu className="h-5 w-5" />
        </Button>
      )}
    </div>
  );
}
