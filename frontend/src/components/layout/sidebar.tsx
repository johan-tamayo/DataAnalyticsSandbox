"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";
import { Button, buttonVariants } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { Home, FolderOpen, MessageSquare, Settings, ChevronLeft, Plus } from "lucide-react";

interface SidebarProps {
  className?: string;
  onCollapse?: (collapsed: boolean) => void;
}

export function Sidebar({ className, onCollapse }: SidebarProps) {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = React.useState(false);

  const toggleCollapse = () => {
    const newState = !collapsed;
    setCollapsed(newState);
    onCollapse?.(newState);
  };

  const navigation = [
    {
      name: "Home",
      href: "/",
      icon: Home,
      active: pathname === "/",
    },
    {
      name: "Projects",
      href: "/projects",
      icon: FolderOpen,
      active: pathname.startsWith("/projects"),
    },
  ];

  return (
    <div
      className={cn(
        "flex h-screen flex-col border-r bg-background transition-all duration-300",
        collapsed ? "w-16" : "w-64",
        className
      )}
    >
      {/* Sidebar Header */}
      <div className="flex h-16 items-center border-b px-4">
        <Link
          href="/"
          className={cn("flex items-center gap-2", collapsed && "justify-center w-full")}
        >
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-foreground">
            <MessageSquare className="h-5 w-5" />
          </div>
          {!collapsed && <span className="font-semibold">AIDO</span>}
        </Link>
      </div>

      {/* Navigation */}
      <ScrollArea className="flex-1 px-3 py-4">
        <div className="space-y-1">
          {navigation.map((item) => {
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  buttonVariants({
                    variant: item.active ? "secondary" : "ghost",
                  }),
                  "w-full justify-start",
                  collapsed && "justify-center px-2"
                )}
                title={collapsed ? item.name : undefined}
              >
                <Icon className="h-5 w-5 shrink-0" />
                {!collapsed && <span>{item.name}</span>}
              </Link>
            );
          })}
        </div>

        {!collapsed && (
          <>
            <Separator className="my-4" />

            <div className="space-y-2">
              <div className="flex items-center justify-between px-2">
                <h3 className="text-sm font-semibold text-muted-foreground">Recent Projects</h3>
                <Button variant="ghost" size="icon-xs">
                  <Plus className="h-4 w-4" />
                </Button>
              </div>
              <div className="space-y-1">
                <p className="px-2 py-2 text-xs text-muted-foreground">No recent projects</p>
              </div>
            </div>
          </>
        )}
      </ScrollArea>

      {/* Sidebar Footer */}
      <div className="border-t p-3 space-y-1">
        <Button
          variant="ghost"
          className={cn("w-full", collapsed ? "justify-center px-2" : "justify-start")}
          onClick={toggleCollapse}
          title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          <ChevronLeft
            className={cn("h-5 w-5 shrink-0 transition-transform", collapsed && "rotate-180")}
          />
          {!collapsed && <span>Collapse</span>}
        </Button>

        <Link
          href="/settings"
          className={cn(
            buttonVariants({ variant: "ghost" }),
            "w-full",
            collapsed ? "justify-center px-2" : "justify-start"
          )}
          title={collapsed ? "Settings" : undefined}
        >
          <Settings className="h-5 w-5 shrink-0" />
          {!collapsed && <span>Settings</span>}
        </Link>
      </div>
    </div>
  );
}
