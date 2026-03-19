import { z } from "zod";

export const versionFormSchema = z.object({
  name: z.string().min(1, "Version name is required").max(255),
  description: z.string().optional(),
});

export type VersionFormData = z.infer<typeof versionFormSchema>;
