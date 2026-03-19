import { z } from "zod";

export const projectFormSchema = z.object({
  name: z.string().min(1, "Project name is required").max(100),
  description: z.string(),
});

export type ProjectFormData = z.infer<typeof projectFormSchema>;
